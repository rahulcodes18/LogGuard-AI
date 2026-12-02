from pathlib import Path

import pandas as pd

from lad_dashboard.service import (
    csv_report,
    generate_synthetic_logs,
    html_report,
    json_report,
    parse_uploaded_bytes,
    run_analysis,
    submit_feedback,
    list_feedback,
    validate_upload,
)
import os
import tempfile


def test_validate_upload():
    valid, message = validate_upload("app.log", 1024)
    assert valid
    assert message == ""
    assert not validate_upload("app.exe", 1024)[0]
    assert not validate_upload("app.log", 0)[0]
    assert not validate_upload("app.log", 11 * 1024 * 1024)[0]


def test_parse_log_file():
    frame = parse_uploaded_bytes(
        "app.log",
        b"2026-12-02 INFO Application started successfully\n"
        b"2026-12-02 ERROR Database connection timeout\n",
    )
    assert len(frame) == 2
    assert "Application started successfully" in frame["message"].tolist()[0]


def test_parse_json_and_csv():
    json_frame = parse_uploaded_bytes(
        "logs.json",
        b'[{"message":"request complete","timestamp":"2026-12-02"}]',
    )
    assert len(json_frame) == 1
    csv_frame = parse_uploaded_bytes(
        "logs.csv",
        b"timestamp,message\n2026-12-02,authentication failed",
    )
    assert len(csv_frame) == 1
    assert csv_frame.iloc[0]["message"] == "authentication failed"


def test_empty_and_invalid_inputs():
    assert parse_uploaded_bytes("app.log", b"").empty
    try:
        parse_uploaded_bytes("logs.json", b'{"not_logs":"wrong"}')
    except ValueError:
        pass
    else:
        raise AssertionError("Expected invalid JSON structure to raise")


def test_synthetic_logs_are_labeled():
    frame = generate_synthetic_logs(100)
    assert len(frame) == 100
    assert bool(frame["synthetic"].all())
    assert set(frame["severity"].unique()) >= {"INFO", "WARN", "ERROR"}


def test_report_generation():
    frame = pd.DataFrame([
        {"predict_id": "1", "message": "normal", "anomaly": 0,
         "anomaly_score": 0.1, "severity_heuristic": "Low"},
        {"predict_id": "2", "message": "database timeout", "anomaly": 1,
         "anomaly_score": 4.2, "severity_heuristic": "High"},
    ])
    assert b"normal" in csv_report(frame)
    analysis = {
        "timestamp": "2026-12-02T12:00:00",
        "total_logs": 2,
        "normal_logs": 1,
        "anomalous_logs": 1,
        "anomaly_rate": 50.0,
        "duration_seconds": 1.25,
        "threshold": 3.1,
        "workflow": "Combined Word2Vec + SOM train and detect",
        "results": frame,
    }
    assert b"database timeout" in json_report(analysis)
    assert b"<html>" in html_report(analysis)


def test_real_pipeline_smoke():
    frame = generate_synthetic_logs(12)
    analysis = run_analysis(frame, 3.1)
    assert analysis["total_logs"] == 12
    assert analysis["normal_logs"] + analysis["anomalous_logs"] == 12
    assert "anomaly_score" in analysis["results"].columns


def test_feedback_persistence(tmp_path):
    os.environ["SQL_CONNECT"] = f"sqlite:///{tmp_path / 'feedback.db'}"
    os.environ["CUSTOMER_ID"] = "TEST-CUSTOMER"
    predict_id = "lad-test-feedback-id"
    result = submit_feedback(predict_id, True, "Model classification review")
    assert result["feedback_service"] == "success"
    records = list_feedback()
    assert any(record["predict_id"] == predict_id for record in records)
