from __future__ import annotations

import csv
import json
import logging
import os
import sys
import tempfile
import time
import uuid
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Iterable
from functools import lru_cache

import pandas as pd

from anomaly_detector.config import Configuration
from anomaly_detector.core.detector_pipeline import DetectorPipeline
from anomaly_detector.facade import Facade
from anomaly_detector.fact_store.app import create_app
from anomaly_detector.fact_store.app.models.controller import readall_feedback, write_feedback


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
HISTORY_PATH = DATA_DIR / "detection_history.json"
FEEDBACK_DB_PATH = DATA_DIR / "feedback.db"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".log", ".txt", ".json", ".csv"}

LOGGER = logging.getLogger("lad_dashboard")
logging.basicConfig(level=logging.INFO)


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "models").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports").mkdir(parents=True, exist_ok=True)


def validate_upload(filename: str, size: int) -> tuple[bool, str]:
    if not filename:
        return False, "No file name was provided."
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        return False, "Unsupported file type. Use .log, .txt, .json, or .csv."
    if size <= 0:
        return False, "The uploaded file is empty."
    if size > MAX_UPLOAD_BYTES:
        return False, "The uploaded file exceeds the 10 MB limit."
    return True, ""


def parse_uploaded_bytes(filename: str, content: bytes) -> pd.DataFrame:
    suffix = Path(filename).suffix.lower()
    text = content.decode("utf-8-sig")
    if suffix == ".json":
        payload = json.loads(text)
        records = payload if isinstance(payload, list) else payload.get("logs", payload)
        if not isinstance(records, list):
            raise ValueError("JSON must contain a list of log records or a 'logs' list.")
        frame = pd.json_normalize(records)
    elif suffix == ".csv":
        from io import StringIO
        frame = pd.read_csv(StringIO(text))
    else:
        records = []
        for index, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 2)
            if len(parts) >= 3:
                timestamp, severity, message = parts[0], parts[1], parts[2]
            else:
                timestamp, severity, message = None, None, line
            records.append({
                "timestamp": timestamp,
                "severity": severity,
                "message": message,
                "line_number": index,
            })
        frame = pd.DataFrame(records)
    if frame.empty:
        return frame
    message_col = next(
        (column for column in frame.columns if str(column).lower() in {
            "message", "log_message", "log", "text", "msg"
        }),
        None,
    )
    if message_col is None:
        text_columns = [column for column in frame.columns if frame[column].dtype == "object"]
        message_col = text_columns[0] if text_columns else None
    if message_col is None:
        raise ValueError("No text field suitable for log messages was found.")
    frame["message"] = frame[message_col].fillna("").astype(str)
    for name in ("timestamp", "severity"):
        if name not in frame.columns:
            frame[name] = None
    frame["line_number"] = frame.get("line_number", pd.Series(range(1, len(frame) + 1)))
    return frame


def load_sample_logs() -> pd.DataFrame:
    sample_paths = [
        ROOT / "validation_data" / "orders-500.log",
        ROOT / "validation_data" / "ecommerce.log",
    ]
    for path in sample_paths:
        if path.exists():
            return parse_uploaded_bytes(path.name, path.read_bytes())
    return generate_synthetic_logs(50)


def generate_synthetic_logs(count: int = 100) -> pd.DataFrame:
    count = max(1, min(count, 1000))
    templates = [
        ("INFO", "HTTP 200 request completed successfully for /api/orders"),
        ("INFO", "Application heartbeat healthy"),
        ("INFO", "Cache refresh completed"),
        ("WARN", "Memory usage reached 85 percent"),
        ("WARN", "Request queue latency is above threshold"),
        ("ERROR", "Authentication failure for invalid user session"),
        ("ERROR", "Database connection error: connection timeout"),
        ("ERROR", "HTTP 500 internal server error in payment service"),
        ("ERROR", "Request timeout while calling inventory service"),
        ("ERROR", "Network failure while connecting to upstream gateway"),
    ]
    now = datetime.now()
    rows = []
    for index in range(count):
        severity, message = templates[index % len(templates)]
        rows.append({
            "timestamp": (now.replace(microsecond=0)).isoformat(),
            "severity": severity,
            "message": message,
            "line_number": index + 1,
            "synthetic": True,
        })
    return pd.DataFrame(rows)


def frame_to_pipeline_log(frame: pd.DataFrame) -> list[dict]:
    records = []
    for _, row in frame.iterrows():
        record = {"message": str(row.get("message", "")).strip()}
        if row.get("timestamp") is not None:
            record["timestamp"] = str(row["timestamp"])
        if row.get("severity") is not None:
            record["severity"] = str(row["severity"])
        record["source_line"] = int(row.get("line_number", len(records) + 1))
        records.append(record)
    return [record for record in records if record["message"]]


def write_pipeline_input(records: list[dict], directory: Path) -> tuple[Path, Path]:
    input_path = directory / "lad_input.json"
    output_path = directory / "lad_output.json"
    input_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    output_path.write_text("[]", encoding="utf-8")
    return input_path, output_path


def configure_pipeline(input_path: Path, output_path: Path, threshold: float) -> Configuration:
    config = Configuration(prefix="LAD")
    config.STORAGE_DATASOURCE = "local"
    config.STORAGE_DATASINK = "local"
    config.LS_INPUT_PATH = str(input_path)
    config.LS_OUTPUT_PATH = str(output_path)
    config.LS_OUTPUT_RWA_MODE = "w"
    config.INFER_ANOMALY_THRESHOLD = float(threshold)
    config.INFER_LOOPS = 1
    config.INFER_TIME_SPAN = 60
    config.TRAIN_UPDATE_MODEL = False
    config.MODEL_DIR = str(ROOT / "models")
    config.MODEL_PATH = str(ROOT / "models" / "SOM.model")
    config.W2V_MODEL_PATH = str(ROOT / "models" / "W2V.model")
    config.SOMPY_NODE_MAP = 24
    config.W2V_ITER = 5
    config.W2V_MIN_COUNT = 1
    config.W2V_WORKERS = 1
    config.PARALLELISM = 1
    return config


def normalize_result(payload: object, source_records: list[dict]) -> pd.DataFrame:
    if isinstance(payload, dict):
        payload = payload.get("results", payload.get("logs", []))
    if not isinstance(payload, list):
        payload = []
    if not payload:
        return pd.DataFrame(source_records)
    frame = pd.json_normalize(payload)
    if "anomaly" not in frame.columns:
        frame["anomaly"] = 0
    if "message" not in frame.columns:
        frame["message"] = [record["message"] for record in source_records[:len(frame)]]
    frame["anomaly"] = pd.to_numeric(frame["anomaly"], errors="coerce").fillna(0).astype(int)
    if "anomaly_score" in frame.columns:
        frame["anomaly_score"] = pd.to_numeric(frame["anomaly_score"], errors="coerce")
    else:
        frame["anomaly_score"] = None
    if "predict_id" not in frame.columns:
        frame["predict_id"] = [str(uuid.uuid4()) for _ in range(len(frame))]
    if "timestamp" not in frame.columns:
        frame["timestamp"] = [record.get("timestamp") for record in source_records[:len(frame)]]
    if "severity" not in frame.columns:
        frame["severity"] = [record.get("severity") for record in source_records[:len(frame)]]
    frame["severity_heuristic"] = frame.apply(derive_severity, axis=1)
    return frame


def derive_severity(row: pd.Series) -> str:
    message = str(row.get("message", "")).lower()
    score = row.get("anomaly_score")
    if "database" in message or "authentication" in message or "500" in message:
        base = "Critical"
    elif "timeout" in message or "network" in message or "memory" in message:
        base = "High"
    elif "warning" in message or "warn" in message:
        base = "Medium"
    else:
        base = "Low"
    if row.get("anomaly") == 1:
        return base
    return "Low"


def run_analysis(frame: pd.DataFrame, threshold: float = 3.1) -> dict:
    ensure_directories()
    records = frame_to_pipeline_log(frame)
    if not records:
        raise ValueError("No valid log records were provided.")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="lad_") as temp_dir:
        input_path, output_path = write_pipeline_input(records, Path(temp_dir))
        config = configure_pipeline(input_path, output_path, threshold)
        DetectorPipeline().clear()
        facade = Facade(config=config, tracing_enabled=False)
        facade.run(single_run=True)
        elapsed = time.perf_counter() - started
        payload = json.loads(output_path.read_text(encoding="utf-8")) if output_path.exists() else []
    results = normalize_result(payload, records)
    analyzed = len(results)
    anomalous = int(results["anomaly"].sum()) if "anomaly" in results.columns else 0
    normal = analyzed - anomalous
    return {
        "analysis_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "duration_seconds": round(elapsed, 3),
        "total_logs": analyzed,
        "normal_logs": normal,
        "anomalous_logs": anomalous,
        "anomaly_rate": (anomalous / analyzed * 100.0) if analyzed else 0.0,
        "threshold": threshold,
        "model_status": "Available",
        "workflow": "Combined Word2Vec + SOM train and detect",
        "results": results,
        "synthetic": bool(frame.get("synthetic", pd.Series(dtype=bool)).fillna(False).any()),
    }


def train_models(frame: pd.DataFrame) -> dict:
    ensure_directories()
    records = frame_to_pipeline_log(frame)
    if not records:
        raise ValueError("No valid log records were provided.")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="lad_train_") as temp_dir:
        input_path, output_path = write_pipeline_input(records, Path(temp_dir))
        config = configure_pipeline(input_path, output_path, 3.1)
        DetectorPipeline().clear()
        Facade(config=config, tracing_enabled=False).train()
    elapsed = time.perf_counter() - started
    return {
        "success": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "duration_seconds": round(elapsed, 3),
        "training_logs": len(records),
        "model_status": "Training completed",
    }


def save_history(analysis: dict) -> None:
    ensure_directories()
    history = load_history()
    record = {key: value for key, value in analysis.items() if key != "results"}
    history.append(record)
    HISTORY_PATH.write_text(json.dumps(history[-100:], ensure_ascii=False, indent=2), encoding="utf-8")


def load_history() -> list[dict]:
    if not HISTORY_PATH.exists():
        return []
    try:
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def configure_feedback_database() -> None:
    ensure_directories()
    os.environ["CUSTOMER_ID"] = os.getenv("CUSTOMER_ID", "LOCAL-DEMO")
    os.environ["SQL_CONNECT"] = os.getenv(
        "SQL_CONNECT",
        f"sqlite:///{FEEDBACK_DB_PATH.as_posix()}",
    )


@lru_cache(maxsize=4)
def feedback_app(sql_connect: str, customer_id: str):
    os.environ["SQL_CONNECT"] = sql_connect
    os.environ["CUSTOMER_ID"] = customer_id
    return create_app()


def submit_feedback(lad_id: str, is_anomaly: bool, message: str) -> dict:
    if not lad_id:
        raise ValueError("lad_id is required.")
    configure_feedback_database()
    app = feedback_app(os.getenv("SQL_CONNECT"), os.getenv("CUSTOMER_ID"))
    with app.app_context():
        write_feedback(
            predict_id=lad_id,
            message=(message or "").strip()[:2000],
            anomaly_status=bool(is_anomaly),
            customer_id=os.getenv("CUSTOMER_ID", "LOCAL-DEMO"),
        )
    return {"feedback_service": "success"}


def list_feedback() -> list[dict]:
    configure_feedback_database()
    app = feedback_app(os.getenv("SQL_CONNECT"), os.getenv("CUSTOMER_ID"))
    with app.app_context():
        return readall_feedback()


def csv_report(results: pd.DataFrame) -> bytes:
    return results.to_csv(index=False).encode("utf-8-sig")


def json_report(analysis: dict) -> bytes:
    payload = {key: value for key, value in analysis.items() if key != "results"}
    payload["detection_results"] = analysis["results"].where(pd.notna(analysis["results"]), None).to_dict(orient="records")
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def html_report(analysis: dict) -> bytes:
    results = analysis["results"]
    anomalies = int(results["anomaly"].sum()) if "anomaly" in results.columns else 0
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>AI Log Anomaly Detector Report</title>
<style>body{{font-family:Segoe UI,Arial;background:#f4f7fb;color:#182230;margin:40px}}
.card{{background:white;border:1px solid #dce3ec;border-radius:10px;padding:20px;margin-bottom:16px}}
table{{border-collapse:collapse;width:100%}}th,td{{border-bottom:1px solid #dce3ec;padding:8px;text-align:left}}
th{{background:#eef3f9}}</style></head><body>
<h1>AI Log Anomaly Detector Analysis Report</h1>
<div class="card"><p><strong>Analysis date:</strong> {escape(str(analysis['timestamp']))}</p>
<p><strong>Total logs:</strong> {analysis['total_logs']} &nbsp; <strong>Normal:</strong> {analysis['normal_logs']}
&nbsp; <strong>Anomalous:</strong> {anomalies} &nbsp; <strong>Anomaly rate:</strong> {analysis['anomaly_rate']:.2f}%</p>
<p><strong>Processing duration:</strong> {analysis['duration_seconds']} seconds &nbsp; <strong>Threshold:</strong> {analysis['threshold']}</p>
<p><strong>Model:</strong> Word2Vec + SOMPY &nbsp; <strong>Workflow:</strong> {escape(str(analysis['workflow']))}</p></div>
<div class="card"><table><thead><tr><th>Anomaly ID</th><th>Status</th><th>Score</th><th>Severity heuristic</th><th>Message</th></tr></thead><tbody>
"""
    for _, row in results.iterrows():
        html += "<tr>" + "".join([
            f"<td>{escape(str(row.get('predict_id', '')))}</td>",
            f"<td>{'Anomaly' if row.get('anomaly') == 1 else 'Normal'}</td>",
            f"<td>{escape(str(row.get('anomaly_score', '')))}</td>",
            f"<td>{escape(str(row.get('severity_heuristic', '')))}</td>",
            f"<td>{escape(str(row.get('message', '')))}</td>",
        ]) + "</tr>"
    html += "</tbody></table></div></body></html>"
    return html.encode("utf-8")


def system_info() -> dict:
    import importlib.metadata
    def version(package: str) -> str:
        try:
            return importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            return "Not installed"
    som_available = (ROOT / "models" / "SOM.model").exists()
    w2v_available = (ROOT / "models" / "W2V.model").exists()
    return {
        "python": sys.version.split()[0],
        "app_version": "1.0.0",
        "streamlit": version("streamlit"),
        "plotly": version("plotly"),
        "numpy": version("numpy"),
        "pandas": version("pandas"),
        "gensim": version("gensim"),
        "flask": version("flask"),
        "sqlalchemy": version("sqlalchemy"),
        "som_model": "Available" if som_available else "Not trained",
        "w2v_model": "Available" if w2v_available else "Not trained",
        "database": f"SQLite: {FEEDBACK_DB_PATH}",
        "backend": "Flask 1.0.4 feedback API + SQLite",
    }
