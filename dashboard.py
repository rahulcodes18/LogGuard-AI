from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lad_dashboard.service import (
    csv_report,
    generate_synthetic_logs,
    html_report,
    json_report,
    list_feedback,
    load_history,
    load_sample_logs,
    parse_uploaded_bytes,
    run_analysis,
    save_history,
    submit_feedback,
    system_info,
    train_models,
    validate_upload,
)


BG = "#0B1120"
PANEL = "#111827"
SIDEBAR = "#0F172A"
ACCENT = "#3B82F6"
SUCCESS = "#22C55E"
WARNING = "#F59E0B"
CRITICAL = "#EF4444"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
BORDER = "#243244"
PLOT_COLORS = {"Normal": SUCCESS, "Anomalous": CRITICAL}

st.set_page_config(
    page_title="LogGuard AI | Operations Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    f"""
    <style>
    :root {{
      color-scheme: dark;
      --bg:{BG}; --panel:{PANEL}; --sidebar:{SIDEBAR}; --accent:{ACCENT};
      --success:{SUCCESS}; --warning:{WARNING}; --critical:{CRITICAL};
      --text:{TEXT}; --muted:{MUTED}; --border:{BORDER};
    }}
    html, body, [data-testid="stAppViewContainer"], .stApp {{
      background:var(--bg); color:var(--text); font-family:Inter, "Segoe UI", sans-serif;
    }}
    [data-testid="stHeader"] {{ background:rgba(11,17,32,.92); }}
    [data-testid="stToolbar"], #MainMenu, footer {{ visibility:hidden; }}
    [data-testid="stSidebar"] {{
      background:var(--sidebar); border-right:1px solid var(--border);
      min-width:250px; max-width:250px;
    }}
    [data-testid="stSidebar"] > div:first-child {{ padding:1.15rem .85rem; }}
    .block-container {{ padding:1.45rem 2rem 2.5rem; max-width:1750px; }}
    h1 {{ font-size:1.55rem!important; font-weight:650!important; letter-spacing:-.025em; margin:0!important; }}
    h2 {{ font-size:1.15rem!important; font-weight:620!important; }}
    h3 {{ font-size:.98rem!important; font-weight:600!important; }}
    p, label {{ color:var(--text); }}
    [data-testid="stCaptionContainer"], .stCaption {{ color:var(--muted)!important; }}
    [data-testid="stMetric"] {{
      background:var(--panel); border:1px solid var(--border); border-radius:12px;
      padding:15px 17px; min-height:114px;
    }}
    [data-testid="stMetricLabel"] p {{ color:var(--muted)!important; font-size:.79rem; }}
    [data-testid="stMetricValue"] {{ color:var(--text); font-size:1.65rem; font-weight:650; }}
    [data-testid="stMetricDelta"] {{ font-size:.74rem; }}
    [data-testid="stVerticalBlockBorderWrapper"] {{
      border-color:var(--border)!important; border-radius:12px!important;
      background:var(--panel)!important;
    }}
    [data-testid="stDataFrame"] {{ border:1px solid var(--border); border-radius:10px; overflow:hidden; }}
    .stButton > button, .stDownloadButton > button {{
      border-radius:8px; border:1px solid var(--border); min-height:2.45rem;
      font-weight:550; transition:background .12s ease,border-color .12s ease;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{
      border-color:var(--accent); color:var(--text); background:#17233a;
    }}
    .stButton > button[kind="primary"] {{
      background:var(--accent); border-color:var(--accent); color:white;
    }}
    .stButton > button[kind="primary"]:hover {{ background:#2563EB; }}
    [data-testid="stSidebar"] .stButton > button {{
      text-align:left; justify-content:flex-start; background:transparent;
      border-color:transparent; color:#CBD5E1; padding-left:12px; min-height:2.55rem;
    }}
    [data-testid="stSidebar"] .stButton > button:hover {{
      background:#17233a; border-color:#22344f; color:white;
    }}
    .brand-mark {{
      display:flex; align-items:center; gap:11px; padding:4px 5px 15px;
      border-bottom:1px solid var(--border); margin-bottom:16px;
    }}
    .brand-icon {{
      width:38px;height:38px;border-radius:11px;background:#1d3b68;
      display:flex;align-items:center;justify-content:center;font-size:19px;
      border:1px solid #2c5791;
    }}
    .brand-name {{ color:#fff;font-size:15px;font-weight:700;letter-spacing:.01em; }}
    .brand-subtitle {{ color:var(--muted);font-size:10px;margin-top:3px; }}
    .nav-section {{ color:#64748B;text-transform:uppercase;letter-spacing:.09em;
      font-size:9px;font-weight:700;padding:10px 10px 5px; }}
    .sidebar-footer {{ border-top:1px solid var(--border); margin-top:17px;padding:13px 8px 0; }}
    .status-dot {{ display:inline-block;width:7px;height:7px;border-radius:50%;
      background:var(--success);margin-right:7px; }}
    .header-meta {{ color:var(--muted);font-size:11px;padding-top:5px; }}
    .page-description {{ color:var(--muted);font-size:12px;margin:5px 0 0; }}
    .panel-title {{ font-size:13px;font-weight:620;color:var(--text); }}
    .panel-hint {{ color:var(--muted);font-size:10px;margin-top:3px; }}
    .quick-card {{
      border:1px solid #25416a;background:linear-gradient(115deg,#11213a,#111827 70%);
      border-radius:12px;padding:17px 19px;margin:8px 0 16px;
    }}
    .quick-title {{font-size:14px;font-weight:650;color:white;margin-bottom:4px;}}
    .quick-copy {{font-size:11px;color:var(--muted);}}
    .badge {{
      border:1px solid var(--border);border-radius:999px;padding:4px 9px;
      font-size:10px;font-weight:600;white-space:nowrap;
    }}
    .stage {{
      border:1px solid var(--border);background:#0d1626;border-radius:10px;
      text-align:center;padding:12px 6px;color:#cbd5e1;font-size:10px;
      min-height:54px;display:flex;align-items:center;justify-content:center;
    }}
    .stage-active {{border-color:#315c98;background:#12223b;color:#bfdbfe;}}
    .activity-line {{border-left:2px solid #263951;margin:5px 0 6px 6px;padding:0 0 12px 14px;}}
    .activity-label {{font-size:11px;color:#dbe5f1;}}
    .activity-time {{font-size:10px;color:var(--muted);margin-top:3px;}}
    .empty-note {{border:1px dashed #334155;border-radius:10px;padding:17px;color:var(--muted);
      font-size:11px;text-align:center;background:#0d1626;}}
    .kpi-card {{
      background:var(--panel);border:1px solid var(--border);border-radius:12px;
      box-sizing:border-box;height:126px;padding:13px 14px;display:flex;
      flex-direction:column;justify-content:space-between;overflow:hidden;
    }}
    .kpi-top {{display:flex;align-items:center;gap:7px;color:var(--muted);font-size:10px;font-weight:550;}}
    .kpi-icon {{display:inline-flex;width:24px;height:24px;align-items:center;justify-content:center;
      background:#17263d;color:#93c5fd;border-radius:7px;font-size:12px;}}
    .kpi-value {{font-size:24px;line-height:1.15;font-weight:680;letter-spacing:-.03em;color:var(--text);margin-top:9px;}}
    .kpi-support {{font-size:10px;color:var(--muted);margin-top:5px;}}
    @media(max-width:900px) {{
      .block-container {{padding:1rem 1rem 2rem;}}
      [data-testid="stSidebar"] {{min-width:210px;max-width:210px;}}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

if "logs" not in st.session_state:
    st.session_state.logs = None
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "synthetic" not in st.session_state:
    st.session_state.synthetic = False
if "page" not in st.session_state:
    st.session_state.page = "Overview"
if "threshold" not in st.session_state:
    st.session_state.threshold = 3.1


PAGES = [
    ("Overview", "◫"),
    ("Log Management", "▤"),
    ("AI Detection", "✳"),
    ("Analytics", "▥"),
    ("Anomaly Investigation", "⌕"),
    ("Feedback", "↗"),
    ("Reports", "▧"),
    ("System Settings", "⚙"),
]


def set_page(page: str) -> None:
    st.session_state.page = page


def analysis_now() -> None:
    if st.session_state.logs is None:
        st.error("Load a dataset before running analysis.")
        return
    with st.spinner("Running the Word2Vec and SOM detection pipeline..."):
        try:
            result = run_analysis(st.session_state.logs, st.session_state.threshold)
            st.session_state.analysis = result
            save_history(result)
            st.success(
                f"Analysis complete · {result['total_logs']:,} logs · "
                f"{result['anomalous_logs']:,} anomalies · {result['duration_seconds']:.2f}s"
            )
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")


def load_dataset(source: str) -> None:
    try:
        if source == "synthetic":
            st.session_state.logs = generate_synthetic_logs(100)
            st.session_state.synthetic = True
        else:
            st.session_state.logs = load_sample_logs()
            st.session_state.synthetic = False
        st.success(f"Loaded {len(st.session_state.logs):,} records.")
        st.rerun()
    except Exception as exc:
        st.error(f"Could not load dataset: {exc}")


def panel_heading(title: str, hint: str | None = None, icon: str | None = None) -> None:
    label = f"{icon}  {title}" if icon else title
    st.markdown(f'<div class="panel-title">{label}</div>', unsafe_allow_html=True)
    if hint:
        st.markdown(f'<div class="panel-hint">{hint}</div>', unsafe_allow_html=True)


def empty_panel(message: str) -> None:
    st.markdown(f'<div class="empty-note">{message}</div>', unsafe_allow_html=True)


def panel_container():
    return st.container(border=True)


def chart_layout(fig, height: int = 265):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": TEXT, "family": "Inter, Segoe UI, sans-serif", "size": 10},
        margin={"l": 8, "r": 8, "t": 12, "b": 8},
        legend={"orientation": "h", "y": 1.12, "x": 0, "font": {"size": 9}},
        hoverlabel={"bgcolor": PANEL, "bordercolor": BORDER, "font": {"color": TEXT}},
    )
    fig.update_xaxes(showgrid=True, gridcolor="#1D2939", zeroline=False, linecolor=BORDER)
    fig.update_yaxes(showgrid=True, gridcolor="#1D2939", zeroline=False, linecolor=BORDER)
    return fig


def status_distribution(results: pd.DataFrame) -> pd.DataFrame:
    anomaly = results.get("anomaly", pd.Series(dtype=int))
    values = anomaly.map({0: "Normal", 1: "Anomalous"}).value_counts()
    return pd.DataFrame(
        [
            {"Status": "Normal", "Count": int(values.get("Normal", 0))},
            {"Status": "Anomalous", "Count": int(values.get("Anomalous", 0))},
        ]
    )


def activity_chart(results: pd.DataFrame, key: str, height: int = 270) -> None:
    if "timestamp" not in results.columns:
        empty_panel("Timestamp data is not available in this dataset.")
        return
    timed = results.copy()
    timed["parsed_time"] = pd.to_datetime(timed["timestamp"], errors="coerce")
    timed = timed.dropna(subset=["parsed_time"])
    if timed.empty:
        empty_panel("No parseable timestamps found. Activity timeline is unavailable.")
        return
    timed["Status"] = timed["anomaly"].map({0: "Normal", 1: "Anomalous"})
    counts = (
        timed.set_index("parsed_time")
        .groupby("Status")["message"]
        .resample("min")
        .count()
        .rename("Logs")
        .reset_index()
    )
    fig = px.line(
        counts, x="parsed_time", y="Logs", color="Status", markers=True,
        color_discrete_map=PLOT_COLORS, custom_data=["Status"],
    )
    fig.update_traces(
        hovertemplate="%{x|%Y-%m-%d %H:%M:%S}<br>%{customdata[0]}: %{y} logs<extra></extra>",
        line={"width": 2},
        marker={"size": 5},
    )
    st.plotly_chart(chart_layout(fig, height), use_container_width=True, key=key)


def donut_chart(results: pd.DataFrame, key: str, height: int = 270) -> None:
    counts = status_distribution(results)
    fig = go.Figure(go.Pie(
        labels=counts["Status"],
        values=counts["Count"],
        hole=0.72,
        sort=False,
        marker={"colors": [SUCCESS, CRITICAL], "line": {"color": PANEL, "width": 3}},
        textinfo="none",
        hovertemplate="%{label}: %{value:,} logs (%{percent})<extra></extra>",
    ))
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        showlegend=True,
        legend={"orientation": "h", "y": -0.02, "x": 0.1, "font": {"size": 9, "color": MUTED}},
        annotations=[{
            "text": f"{len(results):,}<br><span style='font-size:9px;color:{MUTED}'>LOGS</span>",
            "showarrow": False,
            "font": {"size": 19, "color": TEXT},
        }],
        hoverlabel={"bgcolor": PANEL, "bordercolor": BORDER, "font": {"color": TEXT}},
    )
    st.plotly_chart(fig, use_container_width=True, key=key)


def severity_chart(results: pd.DataFrame, key: str, height: int = 225) -> None:
    if "severity_heuristic" not in results:
        empty_panel("Severity information is not available.")
        return
    values = results[results["anomaly"] == 1]["severity_heuristic"].fillna("Unknown")
    if values.empty:
        empty_panel("No anomalous records to distribute by severity.")
        return
    counts = values.value_counts().rename_axis("Severity").reset_index(name="Count")
    severity_colors = {"Critical": CRITICAL, "High": "#F97316", "Medium": WARNING, "Low": SUCCESS}
    fig = px.bar(
        counts, x="Severity", y="Count", color="Severity",
        color_discrete_map=severity_colors,
        category_orders={"Severity": ["Critical", "High", "Medium", "Low", "Unknown"]},
    )
    fig.update_traces(hovertemplate="%{x}: %{y} anomalies<extra></extra>")
    fig.update_layout(showlegend=False, bargap=.48)
    st.plotly_chart(chart_layout(fig, height), use_container_width=True, key=key)


def render_kpis(analysis: dict | None, logs: pd.DataFrame | None) -> None:
    values = [
        ("◫", "Total Logs", f"{analysis['total_logs']:,}" if analysis else "0",
         f"{len(logs):,} loaded" if analysis is None and logs is not None else "Analyzed records"),
        ("✓", "Normal Logs", f"{analysis['normal_logs']:,}" if analysis else "—",
         "Within learned pattern" if analysis else "Run analysis to calculate"),
        ("!", "Anomalies Detected", f"{analysis['anomalous_logs']:,}" if analysis else "—",
         "Model-flagged records" if analysis else "No analysis yet"),
        ("%", "Anomaly Rate", f"{analysis['anomaly_rate']:.2f}%" if analysis else "—",
         f"Completed in {analysis['duration_seconds']:.2f}s" if analysis else "Calculated from results"),
    ]
    cols = st.columns(4, gap="medium")
    for col, (icon, label, value, supporting) in zip(cols, values):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-icon">{icon}</span>{label}</div>'
                f'<div class="kpi-value">{value}</div><div class="kpi-support">{supporting}</div></div>',
                unsafe_allow_html=True,
            )


def recent_anomalies_table(results: pd.DataFrame, key_suffix: str = "overview") -> None:
    anomalies = results[results.get("anomaly", 0) == 1].copy()
    if anomalies.empty:
        empty_panel("No anomalies were detected in this analysis.")
        return
    view = pd.DataFrame()
    view["Timestamp"] = anomalies.get("timestamp", pd.Series(["Unavailable"] * len(anomalies))).fillna("Unavailable")
    view["Log message"] = anomalies.get("message", pd.Series([""] * len(anomalies))).astype(str)
    view["Status"] = "Anomalous"
    if "severity_heuristic" in anomalies:
        view["Severity*"] = anomalies["severity_heuristic"].fillna("Unavailable")
    view["Model score"] = anomalies.get("anomaly_score", pd.Series([None] * len(anomalies)))
    st.dataframe(
        view.head(10),
        use_container_width=True,
        hide_index=True,
        key=f"anomaly_table_{key_suffix}",
        column_config={
            "Status": st.column_config.TextColumn("Status", help="Predicted by the SOM anomaly score"),
            "Severity*": st.column_config.TextColumn("Severity*", help="Rule-based heuristic, not a model prediction"),
            "Log message": st.column_config.TextColumn("Log message", width="large"),
        },
    )
    if st.button("Investigate anomalies  →", key=f"investigate_{key_suffix}"):
        set_page("Anomaly Investigation")
        st.rerun()


def render_quick_start() -> None:
    st.markdown(
        '<div class="quick-card"><div class="quick-title">Quick start · Analyze your first log dataset</div>'
        '<div class="quick-copy">Load a sample or upload logs, then run the original Word2Vec + SOM pipeline.</div></div>',
        unsafe_allow_html=True,
    )
    upload_col, sample_col, synthetic_col, run_col = st.columns([1.45, 1, 1, 1.05], gap="small")
    with upload_col:
        quick_upload = st.file_uploader(
            "Upload log file",
            type=["log", "txt", "json", "csv"],
            label_visibility="collapsed",
            key="quick_upload",
        )
        if quick_upload is not None:
            valid, message = validate_upload(quick_upload.name, quick_upload.size)
            if valid:
                try:
                    st.session_state.logs = parse_uploaded_bytes(quick_upload.name, quick_upload.getvalue())
                    st.session_state.synthetic = False
                    st.toast(f"Loaded {len(st.session_state.logs):,} records from {quick_upload.name}")
                except Exception as exc:
                    st.error(f"Upload failed: {exc}")
            else:
                st.error(message)
    if sample_col.button("▤  Sample", use_container_width=True, key="quick_sample"):
        load_dataset("sample")
    if synthetic_col.button("✳  Synthetic", use_container_width=True, key="quick_synthetic"):
        load_dataset("synthetic")
    if run_col.button("▶  Run AI", type="primary", use_container_width=True, key="quick_run"):
        analysis_now()


with st.sidebar:
    st.markdown(
        '<div class="brand-mark"><div class="brand-icon">🛡️</div><div>'
        '<div class="brand-name">LogGuard AI</div>'
        '<div class="brand-subtitle">Intelligent Operations Platform</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="nav-section">Workspace</div>', unsafe_allow_html=True)
    for label, icon in PAGES:
        prefix = "● " if st.session_state.page == label else "  "
        if st.button(f"{prefix}{icon}  {label}", key=f"nav_{label}", use_container_width=True):
            set_page(label)
            st.rerun()

    st.markdown('<div class="sidebar-footer">', unsafe_allow_html=True)
    st.markdown(
        f'<div style="font-size:10px;color:{MUTED};margin-bottom:9px">'
        f'<span class="status-dot"></span>Pipeline ready</div>',
        unsafe_allow_html=True,
    )
    st.caption(f"Data source · {'Synthetic demo' if st.session_state.synthetic else 'Local upload' if st.session_state.logs is not None else 'Not connected'}")
    st.caption("Version 1.0.0 · Windows local")
    st.markdown("</div>", unsafe_allow_html=True)


page = st.session_state.page
page_description = {
    "Overview": "Monitor log activity, model findings, and system health.",
    "Log Management": "Ingest, inspect, and prepare local log datasets.",
    "AI Detection": "Configure and execute the Word2Vec + SOM anomaly pipeline.",
    "Analytics": "Explore detection patterns and compare analysis runs.",
    "Anomaly Investigation": "Inspect model-flagged records and investigation context.",
    "Feedback": "Review stored human classifications and annotate model findings.",
    "Reports": "Export analysis results and summaries.",
    "System Settings": "Application version, dependencies, health, and pipeline details.",
}
last_analysis = (
    st.session_state.analysis.get("timestamp", "Unavailable")
    if st.session_state.analysis else "No analysis yet"
)

head_left, head_status, head_refresh, head_run = st.columns([3.3, 1.4, .55, 1.75], gap="small")
with head_left:
    st.markdown(f"<h1>{page}</h1>", unsafe_allow_html=True)
    st.markdown(f'<div class="page-description">{page_description[page]}</div>', unsafe_allow_html=True)
with head_status:
    st.markdown(
        f'<div style="padding-top:5px"><span class="status-dot"></span>'
        f'<span style="font-size:11px;color:{TEXT}">System operational</span></div>'
        f'<div class="header-meta">Last run · {last_analysis}</div>',
        unsafe_allow_html=True,
    )
with head_refresh:
    if st.button("↻", help="Refresh dashboard data", key=f"header_refresh_{page}"):
        st.rerun()
with head_run:
    if st.button("▶  Run analysis", type="primary", use_container_width=True, key=f"header_run_{page}"):
        analysis_now()

analysis = st.session_state.analysis
logs = st.session_state.logs


if page == "Overview":
    if analysis is None:
        render_quick_start()
        analysis = st.session_state.analysis
        logs = st.session_state.logs
    render_kpis(analysis, logs)

    chart_left, chart_right = st.columns([1.85, 1], gap="medium")
    with chart_left, panel_container():
        panel_heading("Log Activity Timeline", "Minute-level event volume by model result", "◷")
        if analysis is not None:
            activity_chart(analysis["results"], "overview_timeline", 255)
        else:
            empty_panel("Activity will appear here after analysis. Timestamp coverage depends on the input logs.")
    with chart_right, panel_container():
        panel_heading("Normal vs Anomalous", "Model classification distribution", "◉")
        if analysis is not None:
            donut_chart(analysis["results"], "overview_donut", 255)
        else:
            empty_panel("No analyzed records yet.")

    dist_col, model_col = st.columns([1, 1], gap="medium")
    with dist_col, panel_container():
        panel_heading("Anomaly Distribution", "Severity heuristics for model-flagged records", "▥")
        if analysis is not None:
            severity_chart(analysis["results"], "overview_severity", 210)
            st.caption("Severity is a rule-based heuristic; anomaly status comes from the model.")
        else:
            empty_panel("Anomaly severity distribution will be calculated from actual model results.")
    info = system_info()
    with model_col, panel_container():
        panel_heading("AI Model & Pipeline Status", "Current local model artifacts and workflow", "✳")
        stage_cols = st.columns(6, gap="small")
        stages = ["Log Input", "Preprocess", "Word2Vec", "SOM Model", "Detection", "Results"]
        for stage_col, stage in zip(stage_cols, stages):
            with stage_col:
                stage_col.markdown(
                    f'<div class="stage {"stage-active" if analysis else ""}">{stage}</div>',
                    unsafe_allow_html=True,
                )
        st.markdown("")
        status_cols = st.columns(3)
        status_cols[0].metric("Pipeline", "Ready")
        status_cols[1].metric("Word2Vec", info["w2v_model"])
        status_cols[2].metric("SOM model", info["som_model"])

    with panel_container():
        panel_heading("Recent Anomalies", "Latest model-flagged records · select a row for investigation", "!")
        if analysis is not None:
            recent_anomalies_table(analysis["results"])
        else:
            empty_panel("Anomalies will be listed here after the first real analysis.")

    health_col, activity_col = st.columns([1, 1], gap="medium")
    with health_col, panel_container():
        panel_heading("System Health", "Local application and data readiness", "⌁")
        health_rows = [
            ("Dashboard", "Operational", SUCCESS),
            ("Detection pipeline", "Ready" if logs is not None else "Awaiting logs", SUCCESS if logs is not None else WARNING),
            ("Feedback storage", "SQLite · local", ACCENT),
            ("Last model run", last_analysis, MUTED),
        ]
        for label, value, color in health_rows:
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;padding:8px 1px;'
                f'border-bottom:1px solid {BORDER};font-size:11px">'
                f'<span style="color:{MUTED}">{label}</span><span style="color:{color}">{value}</span></div>',
                unsafe_allow_html=True,
            )
    with activity_col, panel_container():
        panel_heading("Recent Analysis Activity", "Persisted run summaries", "◷")
        history = load_history()
        if history:
            history_df = pd.DataFrame(history[-5:]).sort_values("timestamp", ascending=False)
            cols = [col for col in ["timestamp", "total_logs", "anomalous_logs", "anomaly_rate", "duration_seconds"] if col in history_df]
            st.dataframe(history_df[cols], use_container_width=True, hide_index=True, key="overview_history")
        else:
            empty_panel("Analysis run summaries will appear here after a detection run.")


elif page == "Log Management":
    upload_col, controls_col = st.columns([1.4, 1], gap="medium")
    with upload_col, panel_container():
        panel_heading("Ingest log data", "Drag files into the upload area or browse · 10 MB maximum", "⇧")
        uploaded = st.file_uploader(
            "Supported formats: .log, .txt, .json, .csv",
            type=["log", "txt", "json", "csv"],
            key="management_upload",
        )
        if uploaded is not None:
            valid, message = validate_upload(uploaded.name, uploaded.size)
            if not valid:
                st.error(message)
            else:
                try:
                    st.session_state.logs = parse_uploaded_bytes(uploaded.name, uploaded.getvalue())
                    st.session_state.synthetic = False
                    st.success(f"Loaded {len(st.session_state.logs):,} records from {uploaded.name}")
                except Exception as exc:
                    st.error(f"Could not parse file: {exc}")
    with controls_col, panel_container():
        panel_heading("Dataset controls", "Choose data for this analysis", "▤")
        sample_choice = st.selectbox(
            "Sample dataset",
            ["Existing sample logs", "Synthetic demonstration logs"],
            key="management_sample_choice",
        )
        button_a, button_b = st.columns(2)
        if button_a.button("Load selected dataset", type="primary", use_container_width=True, key="management_load"):
            load_dataset("sample" if sample_choice == "Existing sample logs" else "synthetic")
        if button_b.button("Clear dataset", use_container_width=True, key="management_clear"):
            st.session_state.logs = None
            st.session_state.synthetic = False
            st.rerun()
        if st.session_state.synthetic:
            st.warning("Synthetic demonstration dataset · not production telemetry.")

    if logs is not None:
        meta = st.columns(4)
        meta[0].metric("Records", f"{len(logs):,}")
        meta[1].metric("Columns", len(logs.columns))
        meta[2].metric("Timestamp coverage", f"{logs['timestamp'].notna().mean():.0%}" if "timestamp" in logs else "Unavailable")
        meta[3].metric("Source", "Synthetic demo" if st.session_state.synthetic else "Local dataset")
        with panel_container():
            panel_heading("Log preview", "Search records and inspect parsed fields", "⌕")
            search = st.text_input("Search log messages", key="management_search")
            view = logs.copy()
            if search:
                view = view[view["message"].astype(str).str.contains(search, case=False, regex=False)]
            st.dataframe(view.head(200), use_container_width=True, hide_index=True, key="management_preview")
        if st.button("▶  Run Detection", type="primary", key="management_run"):
            analysis_now()
    else:
        empty_panel("No dataset loaded. Upload a log file or choose an available sample dataset.")


elif page == "AI Detection":
    stages = ["Log Input", "Preprocessing", "Word2Vec", "SOM Model", "Anomaly Detection", "Results"]
    stage_cols = st.columns(len(stages), gap="small")
    for index, (col, stage) in enumerate(zip(stage_cols, stages)):
        with col:
            st.markdown(f'<div class="stage {"stage-active" if index == 0 or analysis else ""}">{stage}</div>', unsafe_allow_html=True)
        if index < len(stages) - 1:
            pass

    config_col, dataset_col = st.columns([1, 1], gap="medium")
    with config_col, panel_container():
        panel_heading("Model configuration", "Threshold multiplier used by the existing SOM detector", "⚙")
        st.session_state.threshold = st.slider(
            "Anomaly threshold multiplier", 0.1, 10.0,
            float(st.session_state.threshold), 0.1, key="detection_threshold",
        )
        st.caption("Lower thresholds generally flag more records. Pipeline trains and detects in one combined workflow.")
        if st.button("Train Model", key="detection_train"):
            if logs is None:
                st.error("Load a dataset before training.")
            else:
                with st.spinner("Training the real Word2Vec and SOMPY models..."):
                    try:
                        trained = train_models(logs)
                        st.success(f"Training completed · {trained['duration_seconds']:.2f}s")
                    except Exception as exc:
                        st.error(f"Training failed: {exc}")
    with dataset_col, panel_container():
        panel_heading("Input dataset", "Current records passed to the detection service", "▤")
        if logs is not None:
            st.metric("Log records", f"{len(logs):,}")
            st.caption(f"Source: {'synthetic demonstration data' if st.session_state.synthetic else 'loaded dataset'}")
            st.caption(f"Message field: {'available' if 'message' in logs else 'missing'}")
            st.caption(f"Timestamps: {'available' if 'timestamp' in logs and logs['timestamp'].notna().any() else 'not available'}")
        else:
            empty_panel("No data selected.")

    run_col, run_copy = st.columns([.25, 1.75], gap="medium")
    with run_col:
        run_clicked = st.button("▶  Run Analysis", type="primary", key="detection_run_main")
    with run_copy:
        st.caption("Executes the original Facade combined Word2Vec + SOMPY training and inference pipeline.")
    if run_clicked:
        analysis_now()
        analysis = st.session_state.analysis
    if analysis is not None:
        st.subheader("Latest detection results")
        render_kpis(analysis, logs)
        recent_anomalies_table(analysis["results"], "detection")
        with st.expander("View complete result dataset"):
            st.dataframe(analysis["results"], use_container_width=True, hide_index=True, key="detection_all_results")


elif page == "Analytics":
    if analysis is None:
        empty_panel("Run AI analysis to populate this analytics workspace with real results.")
    else:
        results = analysis["results"].copy()
        filter_col, search_col = st.columns([1, 2])
        with filter_col:
            status_filter = st.multiselect("Classification", ["Normal", "Anomalous"], default=["Normal", "Anomalous"], key="analytics_filter")
        with search_col:
            search = st.text_input("Search messages", key="analytics_search")
        filtered = results[results["anomaly"].map({0: "Normal", 1: "Anomalous"}).isin(status_filter)]
        if search:
            filtered = filtered[filtered["message"].fillna("").astype(str).str.contains(search, case=False, regex=False)]
        a, b = st.columns([1, 1], gap="medium")
        with a, panel_container():
            panel_heading("Anomaly Distribution", "Model result distribution", "◉")
            donut_chart(filtered, "analytics_donut", 250)
        with b, panel_container():
            panel_heading("Severity Distribution", "Heuristic grouping of anomalies only", "▥")
            severity_chart(filtered, "analytics_severity", 250)
        with panel_container():
            panel_heading("Log Activity Timeline", "Timestamped records per minute", "◷")
            activity_chart(filtered, "analytics_timeline", 270)
        freq_col, hist_col = st.columns([1, 1], gap="medium")
        with freq_col, panel_container():
            panel_heading("Frequent Log Messages", "Most common message patterns", "≡")
            frequent = filtered["message"].fillna("").astype(str).value_counts().head(12).rename_axis("Message").reset_index(name="Count")
            if frequent.empty:
                empty_panel("No messages match the current filters.")
            else:
                fig = px.bar(frequent, x="Count", y="Message", orientation="h", text="Count")
                fig.update_traces(marker_color=ACCENT, textposition="outside", hovertemplate="%{y}<br>Count: %{x}<extra></extra>")
                fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"}, margin={"l": 180, "r": 25, "t": 8, "b": 8})
                st.plotly_chart(chart_layout(fig, 280), use_container_width=True, key="analytics_frequent")
        with hist_col, panel_container():
            panel_heading("Detection History", "Anomaly rate across persisted runs", "◷")
            history = load_history()
            if history:
                history_frame = pd.DataFrame(history)
                fig = px.line(history_frame, x="timestamp", y="anomaly_rate", markers=True)
                fig.update_traces(line={"color": ACCENT, "width": 2}, marker={"size": 6})
                fig.update_yaxes(title="Anomaly rate (%)")
                st.plotly_chart(chart_layout(fig, 280), use_container_width=True, key="analytics_history")
            else:
                empty_panel("No completed run history yet.")
        with panel_container():
            panel_heading("Filtered Detection Results", f"{len(filtered):,} records match current filters", "▤")
            st.dataframe(filtered, use_container_width=True, hide_index=True, key="analytics_results")


elif page == "Anomaly Investigation":
    if analysis is None:
        empty_panel("Run AI analysis to investigate actual model-flagged records.")
    else:
        anomalies = analysis["results"][analysis["results"]["anomaly"] == 1]
        if anomalies.empty:
            empty_panel("No anomalies were found in the latest analysis.")
        else:
            table_col, detail_col = st.columns([1.25, 1], gap="medium")
            with table_col, panel_container():
                panel_heading("Anomaly queue", f"{len(anomalies):,} model-flagged records", "!")
                search = st.text_input("Filter anomaly messages", key="investigation_search")
                filtered = anomalies
                if search:
                    filtered = anomalies[anomalies["message"].astype(str).str.contains(search, case=False, regex=False)]
                ids = filtered["predict_id"].astype(str).tolist()
                if ids:
                    selected_id = st.selectbox("Select anomaly ID", ids, key="investigation_id")
                    selected = filtered[filtered["predict_id"].astype(str) == selected_id].iloc[0]
                else:
                    selected = None
                    st.info("No records match the search.")
            with detail_col, panel_container():
                panel_heading("Investigation detail", "Model output and transparent follow-up suggestions", "⌕")
                if selected is not None:
                    badge = selected.get("severity_heuristic", "Unavailable")
                    st.markdown(f'<span class="badge" style="color:{CRITICAL};border-color:#7f3037">ANOMALOUS</span> &nbsp; <span class="badge">{badge} heuristic severity</span>', unsafe_allow_html=True)
                    st.metric("Model score", f"{selected.get('anomaly_score', float('nan')):.4f}" if pd.notna(selected.get("anomaly_score")) else "Unavailable")
                    st.caption(f"Timestamp · {selected.get('timestamp') or 'Unavailable'}")
                    st.code(str(selected.get("message", "")))
                    message = str(selected.get("message", "")).lower()
                    suggestions = []
                    if "database" in message:
                        suggestions.append("Review database reachability, connection pool saturation, and timeout settings.")
                    if "authentication" in message:
                        suggestions.append("Review identity provider status and related authentication events.")
                    if "timeout" in message:
                        suggestions.append("Inspect downstream latency, retry policy, and network paths.")
                    if "500" in message or "server error" in message:
                        suggestions.append("Correlate with nearby application traces and error stack traces.")
                    if "memory" in message:
                        suggestions.append("Review process memory, container limits, and recent deployments.")
                    if not suggestions:
                        suggestions.append("Correlate nearby log entries, traces, and recent configuration changes.")
                    st.markdown("**Suggested checks**")
                    for suggestion in suggestions:
                        st.markdown(f"- {suggestion}")
                    st.caption("Suggestions and severity are heuristics, not verified root causes or model explanations.")
        with panel_container():
            panel_heading("All anomaly records", "Latest analysis results", "▤")
            recent_anomalies_table(anomalies, "investigation")


elif page == "Feedback":
    feedback_col, records_col = st.columns([.9, 1.1], gap="medium")
    with feedback_col, panel_container():
        panel_heading("Submit human review", "Feedback is stored in SQLite and does not automatically retrain models.", "↗")
        if analysis is None:
            empty_panel("Run detection before reviewing model predictions.")
        else:
            anomalies = analysis["results"][analysis["results"]["anomaly"] == 1]
            if anomalies.empty:
                empty_panel("No model anomalies are available for feedback.")
            else:
                ids = anomalies["predict_id"].astype(str).tolist()
                lad_id = st.selectbox("Anomaly", ids, key="feedback_anomaly")
                record = anomalies[anomalies["predict_id"].astype(str) == lad_id].iloc[0]
                st.caption(str(record.get("message", ""))[:400])
                verdict = st.radio("Operator classification", ["True anomaly", "False anomaly"], horizontal=True, key="feedback_verdict")
                comment = st.text_area("Review comment", max_chars=2000, key="feedback_comment")
                if st.button("Submit feedback", type="primary", key="feedback_submit"):
                    try:
                        submit_feedback(lad_id, verdict == "True anomaly", comment)
                        st.success("Feedback stored successfully.")
                    except Exception as exc:
                        st.error(f"Feedback submission failed: {exc}")
    with records_col, panel_container():
        panel_heading("Stored feedback", "Persisted records from the existing feedback store", "▤")
        try:
            records = list_feedback()
            if records:
                data = pd.DataFrame(records)
                if "reported_anomaly_status" in data:
                    verdict_filter = st.selectbox("Filter feedback", ["All", "True anomaly", "False anomaly"], key="feedback_filter")
                    if verdict_filter != "All":
                        expected = verdict_filter == "True anomaly"
                        data = data[data["reported_anomaly_status"] == expected]
                st.dataframe(data, use_container_width=True, hide_index=True, key="feedback_records")
            else:
                empty_panel("No feedback has been recorded.")
        except Exception as exc:
            st.error(f"Could not load feedback records: {exc}")


elif page == "Reports":
    if analysis is None:
        empty_panel("Complete a detection run to generate data-backed reports.")
    else:
        results = analysis["results"]
        report_cols = st.columns(3, gap="medium")
        with report_cols[0], panel_container():
            panel_heading("CSV results", "Row-level model predictions", "▤")
            st.caption(f"{analysis['total_logs']:,} records · UTF-8")
            st.download_button("Download CSV", csv_report(results), "logguard_detection.csv", "text/csv", key="report_csv", use_container_width=True)
        with report_cols[1], panel_container():
            panel_heading("JSON report", "Analysis metadata and detection results", "{ }")
            st.caption(f"Run ID · {analysis['analysis_id'][:12]}")
            st.download_button("Download JSON", json_report(analysis), "logguard_detection.json", "application/json", key="report_json", use_container_width=True)
        with report_cols[2], panel_container():
            panel_heading("HTML summary", "Shareable formatted analysis report", "▧")
            st.caption(f"Completed · {analysis['timestamp']}")
            st.download_button("Download HTML", html_report(analysis), "logguard_summary.html", "text/html", key="report_html", use_container_width=True)
        with panel_container():
            panel_heading("Report summary", "Actual results from the selected analysis", "◫")
            render_kpis(analysis, logs)
            st.caption(f"Workflow: {analysis['workflow']} · Threshold multiplier: {analysis['threshold']}")


elif page == "System Settings":
    info = system_info()
    top = st.columns(4, gap="medium")
    top[0].metric("Application version", info["app_version"])
    top[1].metric("Python", info["python"])
    top[2].metric("Streamlit", info["streamlit"])
    top[3].metric("Application health", "Operational")
    left, right = st.columns([1, 1], gap="medium")
    with left, panel_container():
        panel_heading("Runtime dependencies", "Installed package versions", "⚙")
        deps = pd.DataFrame(
            [{"Component": name, "Version / status": info[key]} for name, key in [
                ("NumPy", "numpy"), ("Pandas", "pandas"), ("Gensim", "gensim"),
                ("Plotly", "plotly"), ("Flask", "flask"), ("SQLAlchemy", "sqlalchemy"),
            ]]
        )
        st.dataframe(deps, use_container_width=True, hide_index=True, key="settings_dependencies")
    with right, panel_container():
        panel_heading("Model and storage status", "Local artifacts and feedback backend", "▤")
        st.metric("Word2Vec model", info["w2v_model"])
        st.metric("SOM model", info["som_model"])
        st.caption(info["backend"])
        st.caption(info["database"])
    with panel_container():
        panel_heading("Detection pipeline", "Implemented components", "✳")
        stages = ["Raw Logs", "Preprocessing", "Word2Vec Embeddings", "SOM Model", "Anomaly Detection", "Analysis", "Human Feedback"]
        cols = st.columns(len(stages), gap="small")
        for index, (col, stage) in enumerate(zip(cols, stages)):
            with col:
                st.markdown(f'<div class="stage {"stage-active" if index < 6 else ""}">{stage}</div>', unsafe_allow_html=True)
            if index < len(stages) - 1:
                pass
        st.caption("Feedback is persisted for review; automatic model retraining from feedback is not implemented.")
    with panel_container():
        panel_heading("Local configuration", "Windows startup and environment", "⌘")
        st.code(
            "PowerShell: .\\run.ps1\n"
            "Direct: .\\venv\\Scripts\\python.exe -m streamlit run dashboard.py\n"
            "Host: 127.0.0.1:8501\n"
            "Data source: Local upload / sample / synthetic demo"
        )
