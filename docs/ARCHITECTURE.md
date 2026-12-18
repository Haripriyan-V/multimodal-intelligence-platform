# System Architecture Overview

**Project:** Integrated AI-Powered Multimodal Intelligence and Decision Support Platform
**Architecture Style:** Modular monolith separation â€” React SPA (`frontend/`) communicating via JSON/Multipart REST (`/api/v1`) with FastAPI (`backend/`), which delegates all analytical computation to decoupled AI modules (`ai_modules/`).

---

## Top-Level Directory Responsibilities

| Directory / File | Responsibility |
| :--- | :--- |
| **`frontend/src/`** | React 18 + Vite + Tailwind CSS user interface designed around everyday plain-English workflows. |
| â”œâ”€â”€ `layouts/DashboardLayout.jsx` | Responsive two-tier website header (Utility Bar + non-overlapping 8-module navigation + mobile drawer + workspace context & footer). |
| â”œâ”€â”€ `components/` | Reusable UI building blocks (`SimpleUi.jsx`, `DatasetUploadPanel.jsx`, `DataPreviewTable.jsx`, `EdaChartsView.jsx`). |
| â”œâ”€â”€ `pages/` | Dedicated module workspaces (`OverviewPage`, `MultimodalPage`, `DataSciencePage`, `MachineLearningPage`, `NlpPage`, `VisionPage`, `GenAiPage`, `DecisionSupportPage`). |
| â”œâ”€â”€ `context/` & `hooks/` | Shared session state (`PlatformContext.jsx`, `usePlatform.js`) for active spreadsheet, active model, backend health polling, and module outputs. |
| â””â”€â”€ `services/` & `utils/` | Typed Fetch wrapper (`api.js`) with timeout/CORS error translation and formatting/download helpers (`formatters.js`). |
| **`backend/`** | FastAPI v1 server handling HTTP routing, schema validation, file persistence, and CORS/error middleware. |
| â”œâ”€â”€ `api/routes/` | Versioned FastAPI routers (`/health`, `/auth`, `/datasets`, `/analysis`, `/ml`, `/ai`, `/decision-support`, `/multimodal`). |
| â”œâ”€â”€ `api/controllers/` | Thin request orchestration translating HTTP inputs to service methods. |
| â”œâ”€â”€ `api/schemas/` | Pydantic request/response models enforcing strict input bounds. |
| â”œâ”€â”€ `api/middleware/` | Origin-scoped `CORSMiddleware`, opt-in HS256 JWT auth (`ENABLE_AUTH`), and centralized JSON exception formatting. |
| â”œâ”€â”€ `services/` | Stateless business services calling `ai_modules` and reading/writing configured storage backends. |
| â””â”€â”€ `config/`, `database/`, `utils/` | `.env` settings loader, pluggable JSON (`metadata_registry.json`) or SQLAlchemy (`SqlMetadataStore` for PostgreSQL/SQLite) store, and safe filename/path resolution. |
| **`ai_modules/`** | Pure Python AI, ML, NLP, Vision, GenAI, Decision Support, and Multimodal logic independent of FastAPI. |
| â”œâ”€â”€ `data_science/` | Spreadsheet ingestion (`CSV`/`Excel`), validation, cleaning, feature engineering, EDA, and Matplotlib charts. |
| â”œâ”€â”€ `machine_learning/` | Leakage-free `ColumnTransformer` pipelines for classification, regression, clustering, tuning, comparison, and explained inference. |
| â”œâ”€â”€ `nlp/` | Decimal-aware preprocessing (NLTK/spaCy), language detection, regex-fallback NER, TF-IDF/transformer summarization/QA/classification, and `.pdf`/`.docx`/`.txt`/`.md`/`.csv` loaders. |
| â”œâ”€â”€ `computer_vision/` | OpenCV image enhancement, MobileNetV3 classification & CNN features, YOLOv8 object detection, DeepLabV3 segmentation, video sampling, with graceful missing-weight notices. |
| â”œâ”€â”€ `generative_ai/` | Env-backed LLM providers (OpenAI, HuggingFace, Gemini, Groq, OpenRouter, Ollama) with auto-fallback, prompt templates, conversation memory, and FAISS RAG pipeline (`embeddings/` + `rag/`). |
| â”œâ”€â”€ `decision_support/` | Domain analyzers (BI & financial risk signals), rule recommender, comparator, and Markdown report builder separating historical data, predictions, and recommendations. |
| â””â”€â”€ `multimodal_orchestrator.py` | Coordinates tabular + ML + NLP + Vision + GenAI + Decision Support pipelines while reporting executed vs. skipped steps. |
| **`datasets/`** | Built-in `sample/` CSVs, uploaded `raw/` spreadsheets, `processed/` cleaned copies, `rag_store/` FAISS indexes, and `metadata_registry.json`. |
| **`models/`** | Serialized Scikit-learn pipelines (`trained/`), model metadata (`model_configs/`), and local pretrained weights (`pretrained/yolov8n.pt`). |
| **`cloud/aws/`** | CloudFormation IaC, S3 storage config, IAM least-privilege policy, EC2 startup/systemd/Nginx configs, CloudWatch alarms, and S3+CloudFront deployment runbook. |
| **`scripts/deployment/`** | Manual EC2 Docker deploy/rollback (`deploy_ec2.sh`) and React S3+CloudFront upload scripts (`deploy_frontend_s3.ps1`, `.sh`). |
| **`tests/`** | Automated `pytest` suites covering unit logic, AI modules, FastAPI endpoints, and end-to-end multimodal integration. |
| **`docs/`** | Architecture, API contract (`API_DOCUMENTATION.md`), model caching guide (`MODEL_SETUP.md`), and progress audit (`IMPLEMENTATION_PROGRESS.md`). |
