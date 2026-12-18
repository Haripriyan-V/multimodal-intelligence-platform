# Model Setup, Pretrained Weights & Environment Configuration

This platform runs in **CPU-compatible mode** out of the box using lightweight, well-supported pretrained models and Scikit-learn pipelines.

---

## 1. Local & Pretrained Models Used

| Module | Model / Architecture | Storage / Cache Location | Purpose |
| :--- | :--- | :--- | :--- |
| **Machine Learning** | Scikit-learn (`RandomForest`, `GradientBoosting`, `LogisticRegression`, `Ridge`, `KMeans`, etc.) | `models/trained/*.joblib` & `models/model_configs/*.json` | Tabular classification, regression, clustering |
| **NLP (Preprocessing & NER)** | `spaCy` (`en_core_web_sm`) & `NLTK` (`PorterStemmer`) | Python site-packages (`en_core_web_sm`) | Lemmatization, noun chunks, NER (`PERSON`, `ORG`, `GPE`, `DATE`, `MONEY`) |
| **NLP (Transformer Sentiment & QA)** | Hugging Face `distilbert-base-uncased-finetuned-sst-2-english`, `distilbert-base-cased-distilled-squad` | `~/.cache/huggingface/hub` (auto-downloaded on first use) | Transformer sentiment & extractive QA (falls back to lexicon / TF-IDF retrieval if offline) |
| **RAG Embeddings & Vector Store** | `sentence-transformers/all-MiniLM-L6-v2` + `faiss-cpu` (`IndexFlatIP`) | `~/.cache/huggingface/hub` + `datasets/rag_store/` | Multi-document chunk indexing & semantic retrieval (falls back to L2 TF-IDF vectors if offline) |
| **Computer Vision (Classification & Features)** | Torchvision `MobileNet_V3_Small_Weights.DEFAULT` (ImageNet-1K) | `~/.cache/torch/hub/checkpoints/` | Image classification (top-K) & 576-D CNN feature extraction |
| **Computer Vision (Object Detection)** | Ultralytics `YOLOv8n` (`yolov8n.pt`) | `models/pretrained/yolov8n.pt` | Multi-object bounding-box detection on images & video frames |
| **Computer Vision (Segmentation)** | Torchvision `DeepLabV3_MobileNet_V3_Large_Weights.DEFAULT` | `~/.cache/torch/hub/checkpoints/` | 21-class semantic segmentation overlay & region coverage |

---

## 2. Downloading / Pre-Caching Models

Run these commands once if preparing an offline or demo environment:

```powershell
# 1. spaCy English model
python -m spacy download en_core_web_sm

# 2. Pre-cache Torchvision & YOLOv8n weights into models/pretrained/
python -c "from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights; mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.DEFAULT)"
python -c "from torchvision.models.segmentation import deeplabv3_mobilenet_v3_large, DeepLabV3_MobileNet_V3_Large_Weights; deeplabv3_mobilenet_v3_large(weights=DeepLabV3_MobileNet_V3_Large_Weights.DEFAULT)"
python -c "from ultralytics import YOLO; YOLO('models/pretrained/yolov8n.pt')"
```

---

## 3. Generative AI API Keys (`.env`)

Copy `.env.example` to `.env` in the repository root and configure at least one LLM provider key for live Generative AI responses:

```ini
OPENAI_API_KEY=sk-...
LLM_MODEL_NAME=gpt-4o-mini

# Or Hugging Face Inference API:
HUGGINGFACE_API_TOKEN=hf_...
```

> If neither key is configured, the Generative AI assistant and Multimodal narrative step return `status: "api_key_required"` along with the verified analytical context and prepared prompt â€” **no fake AI text is ever fabricated**.
