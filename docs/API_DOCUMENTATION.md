# API Endpoint Documentation (`/api/v1`)

Interactive OpenAPI / Swagger documentation is also available at `http://localhost:8000/docs` when the FastAPI backend is running.

---

## Health & Root

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root service metadata and API prefix summary |
| `GET` | `/health` | Lightweight root health check |
| `GET` | `/api/v1/health` | Versioned API health check |
| `GET` | `/api/v1/auth/status` | Check whether optional Bearer JWT authentication is enabled |
| `POST` | `/api/v1/auth/token` | Issue an HS256 JWT token when `ENABLE_AUTH=true` |

## Datasets (`backend/api/routes/datasets.py`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/datasets` | List available `sample`, `raw`, and `processed` CSV/Excel datasets |
| `POST` | `/api/v1/datasets/upload` | Upload `.csv`, `.xlsx`, or `.xls` (`multipart/form-data`, `file` field, 25 MB limit) |
| `GET` | `/api/v1/datasets/{dataset_id}/preview` | Preview columns, dtypes, missing counts, and sample rows |
| `GET` | `/api/v1/datasets/{dataset_id}/download` | Download a raw, sample, or cleaned dataset file |
| `DELETE` | `/api/v1/datasets/{dataset_id}` | Delete an uploaded or processed dataset |

## Data Science & Analysis (`backend/api/routes/analysis.py`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/analysis/eda` | Run statistical summary, correlations, outlier detection, analytical narrative, and chart bundles |
| `POST` | `/api/v1/analysis/clean` | Deduplicate, impute missing values, and optionally cap/remove IQR outliers |
| `POST` | `/api/v1/analysis/engineer` | Run feature engineering (`ColumnTransformer`, datetime expansion, numeric transforms) |
| `POST` | `/api/v1/analysis/chart` | Render server-side Matplotlib PNG (`histogram`, `bar`, `scatter`, `correlation_heatmap`) |

## Machine Learning (`backend/api/routes/ml.py`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/ml/algorithms` | List supported classification, regression, and clustering algorithms |
| `GET` | `/api/v1/ml/suggest-task` | Recommend `classification` vs `regression` for a dataset target column |
| `POST` | `/api/v1/ml/train` | Train & serialize a leakage-free pipeline (with optional `GridSearchCV` tuning) and performance chart |
| `POST` | `/api/v1/ml/compare` | Benchmark and rank multiple algorithms on the same dataset |
| `GET` | `/api/v1/ml/models` | List saved models in `models/model_configs/` |
| `GET` | `/api/v1/ml/models/{model_id}` | Inspect saved model metadata and metrics |
| `POST` | `/api/v1/ml/predict` | Run real-time inference on feature records |

## NLP, Computer Vision & Generative AI (`backend/api/routes/ai_modules.py`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/ai/capabilities` | Inspect active NLP, CV, and GenAI provider readiness |
| `POST` | `/api/v1/ai/nlp/analyze` | Preprocessing + sentiment analysis |
| `POST` | `/api/v1/ai/nlp/run` | Unified NLP (`preprocess`, `sentiment`, `ner`, `summarize`, `classify`, `qa`, `full`) |
| `POST` | `/api/v1/ai/nlp/upload-analyze` | Upload `.txt`, `.md`, `.csv`, `.docx`, or `.pdf` and run NLP pipeline |
| `POST` | `/api/v1/ai/vision/inspect` | Quick image inspection & classification |
| `POST` | `/api/v1/ai/vision/image` | Full image pipeline (`process`, `classify`, `detect`, `segment`, `features`, `full`) |
| `POST` | `/api/v1/ai/vision/video` | Bounded video frame sampling, quality stats, and frame-level YOLO detection |
| `POST` | `/api/v1/ai/genai/prompt-preview` | Render versioned prompt template with variable validation |
| `POST` | `/api/v1/ai/genai/assistant` | Multi-turn grounded assistant & cross-modal explanation (supports `provider="auto"` fallback) |
| `DELETE` | `/api/v1/ai/genai/assistant/{session_id}` | Clear conversation memory for a session |
| `POST` | `/api/v1/ai/rag/documents` | Upload & chunk multiple documents (`.txt`, `.md`, `.csv`, `.docx`, `.pdf`) into FAISS |
| `GET` | `/api/v1/ai/rag/documents` | List indexed documents and chunk counts for a RAG collection |
| `DELETE` | `/api/v1/ai/rag/documents` | Clear indexed documents in a RAG collection |
| `POST` | `/api/v1/ai/rag/query` | Ask a question grounded in FAISS-retrieved chunks with source citations |

## Decision Support & Multimodal Orchestration

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/decision-support/generate` | Generate evidence-backed recommendations, risk flags, domain insights, and Markdown report |
| `GET` | `/api/v1/multimodal/scenarios` | List predefined BI, Financial, and General multimodal scenarios |
| `POST` | `/api/v1/multimodal/analyze` | Unified workflow executing Tabular + ML + NLP + Image/Video + GenAI + Decision Support |
