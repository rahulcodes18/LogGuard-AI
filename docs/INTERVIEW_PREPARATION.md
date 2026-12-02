# AI Log Anomaly Detector - Interview Preparation

## 30-second introduction

I built an end-to-end AIOps log anomaly detection application on top of an existing open-source Python system. It uses Word2Vec to encode log text and a Self-Organizing Map to identify records that differ from the learned pattern. I added a Streamlit enterprise dashboard, isolated Windows execution, persistent human feedback, downloadable reports, tests, and documentation while preserving the original pipeline.

## 1-minute explanation

The problem is that application logs are unstructured and too numerous for manual review. The original LAD system preprocesses logs, trains Word2Vec embeddings and an SOMPY map, calculates each log's distance to the learned map, and compares that score with a threshold. I integrated that real facade into a modular dashboard service and added upload validation, synthetic data, analysis history, rule-based investigation hints, reports, and SQLite feedback. The architecture keeps model execution separate from UI code and uses temporary input/output files so original sample data is not overwritten.

## 3-minute technical explanation

The user uploads or selects logs. A parser creates a dataframe and normalizes a message field. The dashboard adapter creates a temporary JSON file and a temporary output file, then constructs the existing LAD `Configuration` with local storage settings. The facade creates a detector pipeline and runs training followed by inference in a single run. The W2V model converts text fields into vectors, while SOMPY learns a two-dimensional codebook and computes distance between a log vector and codebook nodes. A normalized score above the configured threshold is classified as anomalous. Results are combined with available timestamps and source fields, saved to session state and detection history, visualized in Plotly, and made available for investigation and reporting. Feedback uses the existing Flask-SQLAlchemy controller and SQLite constraints. It is separate from model retraining unless a future verified workflow is added.

## Project explanation

### Problem statement

The system reduces manual log review and highlights records that look different from learned behavior.

### Architecture

The architecture uses:

1. Streamlit for presentation.
2. `lad_dashboard/service.py` for parsing, validation, pipeline integration, feedback, history, and reports.
3. `anomaly_detector.facade.Facade` for workflow orchestration.
4. Storage adapters for local input and output.
5. `W2VModel` for embeddings.
6. `SOMPYModel` for map training and distance calculations.
7. Flask-SQLAlchemy and SQLite for human feedback.

### End-to-end workflow

Upload or generate logs -> parse -> validate -> temporary input -> preprocessing -> Word2Vec -> SOMPY -> anomaly score -> threshold -> result dataframe -> dashboard/history/reports -> optional feedback.

### Technology selection

Streamlit was selected for rapid, Python-native enterprise dashboard delivery. Plotly provides interactive charts. Gensim and SOMPY preserve the original unsupervised algorithm. Flask-SQLAlchemy preserves the upstream feedback contract. SQLite provides an easy persistent Windows local database.

### Word2Vec

Word2Vec learns dense vector representations from log text. The upstream implementation creates one model per dataframe column and uses the message column for vector creation.

### SOM

An SOM is an unsupervised neural map that projects high-dimensional vectors into a node grid. Training learns codebook nodes. Prediction measures the distance from a log vector to the nearest node.

### Anomaly detection logic

The model derives mean and standard deviation metadata during training, calculates normalized distances, and sets a threshold from configuration and metadata. A score above that threshold is model-anomalous.

### Flask API

The original API accepts `POST /api/feedback` with `lad_id`, `is_anomaly`, and `message`; it uses `CUSTOMER_ID` and writes a constrained feedback row.

### Streamlit integration

The dashboard calls a service adapter that imports the existing package rather than duplicating or replacing its algorithm.

### SQLite

SQLite is configured through `SQL_CONNECT` and stores unique prediction IDs, feedback comments, anomaly status, customer ID, and creation date.

### Challenges

The major challenge was preserving Python 3.11 compatibility while maintaining legacy Flask and NumPy behavior. Pandas changed `pandas.io.json.json_normalize`, NumPy 1.26 was retained, Gensim uses `vector_size` and `epochs`, and output directories required isolation.

### Security considerations

Uploads are size-limited and extension-validated. Temporary files are isolated. Credentials are not displayed. Feedback comments are limited to 2000 characters. Existing database uniqueness constraints remain active.

### Performance considerations

SOMPY computation grows with log count and map size. Parallelism and map size are configurable in the legacy settings. Temporary runs avoid overwriting source samples. History is limited to the latest 100 persisted summaries.

### Limitations

Severity and troubleshooting content are heuristics, not model explanations. Feedback is not guaranteed to retrain the model. The inference catalog has a legacy training behavior and the dashboard therefore uses the accurate combined workflow.

### Contributions

Original upstream: LAD core pipeline, W2V, SOMPY, storage and feedback abstractions, Flask application.

New implementation: Streamlit pages, service adapter, upload and synthetic data, history, analytics, reports, Windows scripts, testing, and documentation.

## Resume-ready description

Designed and implemented a Windows-compatible AI AIOps application integrating a legacy Word2Vec/SOMPY anomaly pipeline with Streamlit, Flask-SQLAlchemy, SQLite, interactive Plotly analytics, isolated execution, human feedback, report exports, and automated tests.

## 50 interview questions

### Beginner

1. **What does this project do?** It detects unusual application log records using an unsupervised Word2Vec and SOMPY pipeline.
2. **Why not use a keyword classifier?** Keywords miss context and produce brittle rules.
3. **What is Word2Vec?** A model that maps words or tokens to dense vectors based on their usage.
4. **What is an embedding?** A numeric vector representing semantic or statistical behavior.
5. **What is an SOM?** A neural map that organizes high-dimensional vectors by similarity.
6. **What is anomaly detection?** Identifying records that differ significantly from learned patterns.
7. **What is Streamlit?** A Python framework for interactive data applications.
8. **What is Pandas used for?** Parsing, tabular manipulation, filtering, and reports.
9. **What is Plotly used for?** Interactive browser charts.
10. **Why SQLite?** It is simple, local, persistent, and dependency-light.
11. **What is a threshold?** The score boundary used to separate normal and anomalous records.
12. **What is a facade?** A simplified interface over a complex subsystem.
13. **What is a data adapter?** A component translating between application code and storage or models.
14. **What is preprocessing?** Cleaning and converting raw logs into model-ready fields.
15. **What is synthetic data?** Generated demonstration records clearly labeled for testing.
16. **What is the difference between anomaly and severity?** Anomaly is model classification; severity is a separate heuristic label.
17. **Does false feedback retrain automatically?** No, not in the verified implementation.
18. **What is JSON?** A structured text format for nested and tabular data.
19. **What is a virtual environment?** An isolated Python dependency and interpreter environment.
20. **Why use temporary files?** To prevent dashboard runs from overwriting source samples.

### Intermediate

21. **How are log messages encoded?** Each message is represented through the trained Word2Vec model.
22. **How does SOM prediction work?** It finds the nearest codebook node and returns Euclidean distance.
23. **How is the threshold calculated?** The pipeline combines training mean and standard deviation with configuration multiplier.
24. **Why normalize distances?** It makes scores comparable within the trained map.
25. **How are uploaded files validated?** By extension and maximum byte size.
26. **How does CSV parsing choose a message field?** It prioritizes common message names and then an object/text column.
27. **How is `.log` parsing handled?** Lines are split and timestamp/severity/message fields are extracted when available.
28. **How are missing timestamps handled?** The UI leaves them unavailable instead of fabricating values.
29. **What is human-in-the-loop feedback?** Operators classify predictions and comments persist for future review.
30. **What is `lad_id`?** The unique prediction identifier for a log record.
31. **Why preserve database constraints?** They prevent duplicate prediction feedback and invalid nulls.
32. **How are reports generated?** They convert current result data and analysis metadata into CSV, JSON, or HTML.
33. **What is `Facade.run(single_run=True)`?** It executes the combined pipeline once and exits after one iteration.
34. **Why is standalone inference combined into training?** The legacy catalog route maps inference to a training job.
35. **How is model state persisted?** Joblib saves model dictionaries with metadata.
36. **Why is NumPy 1.26.4 pinned?** It is compatible with the upstream Gensim and scientific stack.
37. **Why use Pandas `json_normalize` carefully?** Pandas 2 placement differs from legacy imports.
38. **What is the Word2Vec `vector_size` parameter?** It sets the dimension of each word vector.
39. **What is `epochs`?** It sets the number of training passes over the vocabulary.
40. **How do you avoid duplicate Streamlit widgets?** Unique widget and chart keys are assigned.

### Advanced

41. **What are the unsupervised learning assumptions?** Training is expected to represent mostly normal behavior.
42. **What can make anomaly thresholds unreliable?** Concept drift, dataset imbalance, and changing log formats.
43. **How would you improve data quality?** Add schema validation, canonicalization, timestamps, and token filters.
44. **How would you scale ingestion?** Use streaming storage, partitions, batching, and distributed inference.
45. **How would you monitor the model?** Track score distributions, anomaly rates, feedback, and drift.
46. **How would you deploy this Windows application?** Package dependencies, configure persistent storage, run as a service, and add authentication.
47. **How would you secure feedback?** Add authentication, authorization, audit logs, and HTTPS.
48. **What is the role of config management?** It separates storage, model, training, and inference settings.
49. **How would you add verified retraining?** Approve feedback batches, build a versioned training job, evaluate, and promote only passing models.
50. **What are the biggest current limitations?** Small/local scale, heuristic severity, no automatic retraining, and resource costs for SOMPY.
