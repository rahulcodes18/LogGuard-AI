# AI Log Anomaly Detector

An end-to-end, Windows-compatible AIOps application for detecting unusual application log records using the original LAD Word2Vec and SOMPY pipeline.

**Subtitle:** Intelligent Log Monitoring and Anomaly Detection Platform

## Overview

This project transforms the legacy Log Anomaly Detector repository into an interview-ready portfolio application with a professional Streamlit dashboard, persistent human feedback, actual detection reports, and Windows startup scripts.

### Problem

Application logs contain a large volume of operational, warning, and error records. Keyword-only rules miss context and hidden patterns, while manually reviewing every line does not scale.

### Solution

The application preprocesses local logs, creates Word2Vec embeddings, trains a Self-Organizing Map, calculates normalized model distances, and writes anomaly classifications. Rule-based severity labels and troubleshooting suggestions are explicitly separate from the model prediction.

## Key features

- Eight working Streamlit pages: Overview, Log Management, AI Anomaly Detection, Analytics, Anomaly Investigation, Feedback Management, Reports, and System Information
- Real Word2Vec and SOMPY training and inference through `Facade.run(single_run=True)`
- `.log`, `.txt`, `.json`, and reliable `.csv` parsing
- 10 MB upload validation and isolated temporary pipeline inputs
- Synthetic demonstration data clearly labeled as synthetic
- Persistent SQLite feedback with the existing `lad_id` API contract
- CSV, JSON, and HTML reports
- Detection history and Plotly visualizations
- Windows setup and startup scripts

## Technology stack

- Python 3.11
- Streamlit
- Plotly
- Pandas and NumPy
- Gensim Word2Vec
- SOMPY
- Flask and Flask-SQLAlchemy
- SQLite
- Joblib

## Architecture

```mermaid
flowchart LR
    A[Log Upload or Sample] --> B[Log Parser and Validator]
    B --> C[Temporary Isolated Input]
    C --> D[Facade]
    D --> E[Preprocessing]
    E --> F[Word2Vec Embeddings]
    F --> G[SOMPY Training and Inference]
    G --> H[Normalized Anomaly Results]
    H --> I[Streamlit Dashboard]
    H --> J[CSV JSON HTML Reports]
    I --> K[Human Feedback]
    K --> L[SQLite Feedback Database]
```

## Pipeline

`Raw Logs -> Preprocessing -> Word2Vec Embeddings -> SOM Model -> Anomaly Detection -> Analysis -> Human Feedback`

The combined train-and-detect control is intentional. The existing `sompy.inference` catalog path is implemented by adding the training job, so the dashboard exposes the accurate combined workflow rather than a misleading inference-only action.

## Installation

### Fresh Windows installation

```powershell
cd C:\Users\lenovo\Downloads\log-anomaly-detector-master\log-anomaly-detector-master
Set-ExecutionPolicy -Scope Process Bypass
.\setup.ps1
```

### Existing virtual environment

```powershell
cd C:\Users\lenovo\Downloads\log-anomaly-detector-master\log-anomaly-detector-master
.\run.ps1
```

Direct entry point:

```powershell
.\venv\Scripts\python.exe -m streamlit run dashboard.py
```

Open `http://127.0.0.1:8501`.

## Compatibility

- Python 3.11.9
- NumPy 1.26.4
- Gensim 4.4.0
- Pandas 2.3.3
- Joblib 1.6.0
- Flask 1.0.4
- Flask-SQLAlchemy 2.5.1
- SQLAlchemy 1.4.54
- Legacy SOMPY compatibility is retained
- Windows execution does not import Gunicorn

The dashboard keeps this codebase's legacy Flask dependency versions because upgrading Flask blindly breaks the original `itsdangerous` JSON API compatibility.

## Usage

1. Open Log Management.
2. Upload a supported file, load the existing sample, or generate labeled synthetic data.
3. Open AI Anomaly Detection.
4. Optionally train the models.
5. Run detection. The existing combined pipeline trains and detects using the real models.
6. Review overview and analytics.
7. Investigate anomalous records.
8. Submit human feedback.
9. Download CSV, JSON, or HTML reports.

## Feedback API

The Flask feedback service preserves:

- `lad_id`: prediction identifier
- `is_anomaly`: `"true"` or `"false"`
- `message`: optional feedback comment
- `CUSTOMER_ID`: customer namespace

Stored at `data/feedback.db` by default. The dashboard uses the existing feedback controller and database constraints.

Start the existing Flask feedback UI separately, if needed:

```powershell
.\venv\Scripts\python.exe app.py ui --env dev --port 5001
```

## Testing

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_dashboard_service.py -q
```

The test suite covers upload validation, log parsing, JSON/CSV parsing, synthetic data labeling, report generation, real pipeline execution, and persistent feedback.

### Verified execution

- 7 dashboard service tests passed.
- 1 real 12-log Word2Vec/SOMPY pipeline smoke test passed in 77.40 seconds.
- Streamlit HTTP endpoint returned `200 OK` on `http://127.0.0.1:8501`.
- Both PowerShell scripts passed syntax parsing.
- The real pipeline produced a 12-result data frame and exercised Word2Vec training, SOMPY training, model loading, inference, and JSON result persistence.

## Documentation

- Interview preparation: [docs/INTERVIEW_PREPARATION.md](docs/INTERVIEW_PREPARATION.md)
- Original repository documentation: [README.rst](README.rst)

## Original attribution

The Word2Vec, SOMPY, facade, storage adapters, pipeline, Flask fact store, and original models are based on the upstream `AICoE/log-anomaly-detector` project. Original license and attribution remain in [LICENSE.rst](LICENSE.rst).

The Streamlit dashboard, service adapter, Windows scripts, synthetic data labeling, reports, analytics, documentation, and test additions are new enhancements in this repository.

## Limitations

- Local file analysis is optimized for text, JSON, and CSV inputs.
- Real-time streaming, Elasticsearch, Kafka, and Prometheus configuration remain upstream capabilities, not all are exercised by the dashboard.
- Severity is heuristic and must not be interpreted as a model prediction.
- Human feedback is persisted but does not automatically retrain the model in the verified implementation.
- SOMPY training can be resource-intensive for large datasets.

## Future enhancements

- Incremental model monitoring
- Verified retraining triggered by administrator approval
- Authenticated multi-user feedback
- Container deployment and CI/CD
- Streaming ingestion
- Model performance drift monitoring
