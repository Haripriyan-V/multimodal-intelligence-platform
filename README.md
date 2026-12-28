<div align="center">

# 🧠 Multimodal Intelligence and Decision Support Platform

**Analyze data, text, images and video in one place, and turn the results into explainable recommendations.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](Dockerfile)
[![AWS](https://img.shields.io/badge/AWS-Deployment%20Ready-232F3E?style=for-the-badge)](cloud/aws/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

</div>

---

## 📌 Overview

This full-stack AI application brings data analysis, machine learning, natural language processing, computer vision and generative AI into a single web interface. It uses a React frontend and a FastAPI backend, with Docker and AWS deployment resources.

## ✨ Features

| Module | Capabilities |
| --- | --- |
| 📊 **Data Science** | CSV/Excel upload, preview, cleaning, feature engineering, exploratory analysis and charts |
| 🤖 **Machine Learning** | Classification, regression and clustering with tuning, comparison, evaluation and prediction |
| 💬 **NLP** | Language detection, sentiment analysis, classification, named entity recognition, summarization and question answering |
| 👁️ **Computer Vision** | Image enhancement, classification (MobileNetV3), detection (YOLOv8), segmentation (DeepLabV3) and video frame analysis |
| ✨ **Generative AI and RAG** | Multi-provider AI assistant with document retrieval using vector embeddings and FAISS |
| 🎯 **Decision Support** | Recommendations, risk analysis, model comparison and reports |
| 🔗 **Multimodal Orchestration** | Combines results from several modules into one analysis |

Where pretrained models are unavailable, several NLP and embedding features fall back to regex, lexicon or TF-IDF methods. See [Model Setup](docs/MODEL_SETUP.md).

## 🏗️ Architecture

```mermaid
flowchart TD
    U[User] --> F[React Dashboard]
    F -->|REST API| B[FastAPI Backend]
    B --> DS[Data Science and ML]
    B --> N[NLP]
    B --> V[Computer Vision]
    B --> G[GenAI Assistant and RAG]
    DS --> M[Multimodal Orchestrator]
    N --> M
    V --> M
    M --> D[Decision Support]
    B --> S[(JSON / SQL Storage)]
```

More detail: [Architecture Guide](docs/ARCHITECTURE.md)

## 🛠️ Tech Stack

| Category | Technologies |
| --- | --- |
| Frontend | React 18, Vite, Tailwind CSS, Lucide Icons |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Data and ML | Pandas, NumPy, SciPy, Matplotlib, scikit-learn |
| Vision and Deep Learning | PyTorch, Torchvision, OpenCV, YOLOv8 |
| NLP | spaCy, NLTK, Hugging Face Transformers |
| Generative AI | OpenAI, Gemini, Groq, OpenRouter, Hugging Face, Ollama |
| Retrieval | Sentence Transformers, FAISS |
| Storage | JSON (default), PostgreSQL or SQLite via SQLAlchemy |
| Cloud and DevOps | Docker, Nginx, AWS |
| Testing | Pytest |

## 🚀 Getting Started

**Prerequisites:** Python 3.10+ (3.11 recommended), Node.js 18+, npm and Git.

### 1. Clone the repository

```bash
git clone https://github.com/Haripriyan-V/multimodal-intelligence-platform.git
cd multimodal-intelligence-platform
```

### 2. Run the backend

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -m spacy download en_core_web_sm

cp .env.example .env             # Windows: copy .env.example .env
python -m uvicorn backend.main:app --reload --port 8000
```

### 3. Run the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Sample datasets are in `datasets/sample/`.

## ⚙️ Configuration

Settings are read from `.env`. See [`.env.example`](.env.example) for the full list.

| Variable | Description |
| --- | --- |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `HUGGINGFACE_API_TOKEN`, | LLM providers. Configure at least one for generated answers |
| `STORAGE_BACKEND` | `json` (default) or `database` |
| `DATABASE_URL` | Connection string for database storage |
| `ENABLE_AUTH` | Turns API authentication on or off |
| `SECRET_KEY` | JWT signing secret |
| `ALLOWED_ORIGINS` | Frontend origins allowed by CORS |
| `MAX_UPLOAD_SIZE_MB` | Maximum upload size |

> 🔒 Never commit your `.env` file, API keys or passwords.

## 📡 API Overview

All routes are under `/api/v1`.

| Route group | Purpose |
| --- | --- |
| `/health` | Health check |
| `/auth` | Authentication status and tokens |
| `/datasets` | Upload, list, preview, download and delete datasets |
| `/analysis` | Analysis, cleaning, feature engineering and charts |
| `/ml` | Train, compare and predict |
| `/ai` | NLP, computer vision and generative AI |
| `/decision-support` | Recommendations |
| `/multimodal` | Combined analysis |

With the backend running, explore the API at [Swagger UI](http://localhost:8000/docs) or [ReDoc](http://localhost:8000/redoc).

## 🧪 Testing

The project has 45 unit, API, AI module and integration tests.

```bash
pytest -v
```

## ☁️ Deployment

### Docker (backend)

```bash
docker build -t multimodal-platform .
docker run -p 8000:8000 --env-file .env multimodal-platform
```

The frontend is built and hosted separately.

### AWS

| Service | Purpose |
| --- | --- |
| EC2 | Backend hosting |
| S3 and CloudFront | Frontend hosting and delivery |
| IAM | Access control |
| CloudWatch | Logging and monitoring |
| CloudFormation | Infrastructure provisioning |

Resources are in [`cloud/aws/`](cloud/aws/). Follow the [Deployment Guide](docs/AWS_DEPLOYMENT_GUIDE.md).

**Before going public:** set `APP_ENV=production`, `DEBUG=false`, `ENABLE_AUTH=true`, a strong `SECRET_KEY` and your frontend domain in `ALLOWED_ORIGINS`, and serve the app over HTTPS.

## 📂 Project Structure

```text
multimodal-intelligence-platform/
├── ai_modules/
│   ├── data_science/
│   ├── machine_learning/
│   ├── nlp/
│   ├── computer_vision/
│   ├── generative_ai/
│   ├── decision_support/
│   └── multimodal_orchestrator.py
├── backend/
│   ├── api/
│   ├── services/
│   ├── config/
│   ├── database/
│   └── main.py
├── frontend/
├── cloud/aws/
├── datasets/
├── models/
├── scripts/deployment/
├── tests/
├── docs/
├── Dockerfile
└── requirements.txt
```

## 👨‍💻 Author

**Haripriyan V**  
Computer Science and Engineering (Artificial Intelligence and Machine Learning)  
V.S.B. Engineering College, Karur  
GitHub: [Haripriyan-V](https://github.com/Haripriyan-V)

## 📄 License

Released under the [MIT License](LICENSE).

<div align="center">

⭐ **If you find this project useful, consider giving it a star.**

</div>
