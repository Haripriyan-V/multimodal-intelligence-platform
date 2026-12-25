"""Structured query-intent classifier and cross-module router for the Unified AI Assistant."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Any, Callable, Dict, List, Optional, Sequence

INTENT_CATEGORIES = (
    "general_knowledge",
    "data_science",
    "machine_learning",
    "nlp",
    "computer_vision",
    "document_rag",
    "dataset_analysis",
    "prediction_forecasting",
    "business_intelligence",
    "decision_support",
    "multimodal_analysis",
    "programming_technical",
)

ASSISTANT_MODES = (
    "auto",
    "general_ai",
    "data_science",
    "machine_learning",
    "nlp",
    "computer_vision",
    "document_rag",
    "cross_module",
    "decision_support",
)

_MODE_TO_DEFAULT_INTENT = {
    "general_ai": "general_knowledge",
    "data_science": "data_science",
    "machine_learning": "machine_learning",
    "nlp": "nlp",
    "computer_vision": "computer_vision",
    "document_rag": "document_rag",
    "cross_module": "multimodal_analysis",
    "decision_support": "decision_support",
}

# Conceptual question patterns (explain / define / write code / compare algorithms conceptually)
_CONCEPTUAL_PREFIXES = re.compile(
    r"^\s*(what is|what are|what's|define|explain|describe|how does|how do|why does|why do|"
    r"difference between|compare|when to use|write a|create a|implement a|show an example of)\b",
    re.IGNORECASE,
)

# Explicit workspace / live-artifact references
_WORKSPACE_REF_RE = re.compile(
    r"\b(my dataset|this dataset|uploaded dataset|my csv|this csv|uploaded csv|my spreadsheet|"
    r"this spreadsheet|my data|these columns|the dataset|dataset summary|dataset profile|"
    r"dataset features|dataset overview|eda summary|eda results|"
    r"(?:summarize|analyze|profile|describe|explain)\s+(?:the\s+|this\s+|my\s+)?(?:\w+\s+){0,2}dataset|"
    r"my model|trained model|models i trained|saved model|these models|my prediction|"
    r"prediction results|these results|these findings|this output|these predictions|"
    r"(?:my|this|the|uploaded)\s+(?:\w+\s+){0,2}(?:image|photo|picture|leaf|pdf)|"
    r"this potato|this tomato|this apple|this corn|this grape|yolo detected|detected in|"
    r"segmentation results|my document|uploaded document|uploaded pdf|my files|the document|"
    r"from the doc|based on my|from my analysis|from my results|above results|overall findings)\b",
    re.IGNORECASE,
)

_PROGRAMMING_RE = re.compile(
    r"\b(python|java|javascript|typescript|react|fastapi|rest api|sql|docker|nginx|html|css|"
    r"decorator|decorators|algorithm|recursion|reverse a string|function|class|oop|async|await|"
    r"http|api endpoint|git|kubernetes|aws)\b",
    re.IGNORECASE,
)
_DS_CONCEPT_RE = re.compile(
    r"\b(exploratory data analysis|eda|missing values?|imputation|correlation|covariance|"
    r"outlier|outliers|feature engineering|normalization|standardization|skewness|histogram|boxplot)\b",
    re.IGNORECASE,
)
_ML_CONCEPT_RE = re.compile(
    r"\b(random forest|logistic regression|decision tree|gradient boosting|ridge|linear regression|"
    r"kmeans|k-means|clustering|overfitting|underfitting|precision|recall|f1|f1-score|roc|auc|"
    r"confusion matrix|cross-validation|hyperparameter|supervised|unsupervised)\b",
    re.IGNORECASE,
)
_NLP_CONCEPT_RE = re.compile(
    r"\b(tokenization|lemmatization|stemming|named entity recognition|ner|sentiment analysis|"
    r"text classification|summarization|keyword extraction|transformer|bert|distilbert|tf-idf|"
    r"word embedding|language detection|topic modeling)\b",
    re.IGNORECASE,
)
_CV_CONCEPT_RE = re.compile(
    r"\b(image segmentation|object detection|yolo|yolov8|deeplab|cnn|convolutional neural network|"
    r"transfer learning|mobilenet|resnet|efficientnet|bounding box|clahe|opencv|computer vision)\b",
    re.IGNORECASE,
)
_BI_CONCEPT_RE = re.compile(
    r"\b(business intelligence|financial risk|technical indicator|demand forecasting|kpi|"
    r"churn|roi|profit margin|market volatility|supply chain)\b",
    re.IGNORECASE,
)

_DATASET_EXEC_RE = re.compile(
    r"\b(analyze my|summarize my|profile my|describe my|correlations? in|missing values? in|"
    r"outliers? in|columns? in|rows? in|uploaded csv|my dataset|this dataset|my spreadsheet|"
    r"dataset summary|dataset profile|dataset features|dataset overview|summarize dataset|"
    r"analyze dataset|eda summary|"
    r"(?:summarize|analyze|profile|describe|explain)\s+(?:the\s+|this\s+|my\s+)?(?:\w+\s+){0,2}dataset)\b",
    re.IGNORECASE,
)
_ML_COMPARE_OR_EXPLAIN_RE = re.compile(
    r"\b(compare .*models?|models? i trained|my trained|my model|best model|which model|"
    r"why did my|feature importance|confusion matrix|accuracy of my|evaluate my model)\b",
    re.IGNORECASE,
)
_PREDICT_EXEC_RE = re.compile(
    r"\b(predict|forecast|estimate|classify|run prediction|make a prediction|suitability for)\b",
    re.IGNORECASE,
)
_NLP_EXEC_RE = re.compile(
    r"\b(analyze the sentiment|sentiment of this|check sentiment|summarize this|summary of this|"
    r"extract entities|named entities in|keywords in|classify this text|detect the language|"
    r"similarity between|answer from this text|analyze this review|analyze this text)\b",
    re.IGNORECASE,
)
_CV_EXEC_RE = re.compile(
    r"\b((?:my|this|the|uploaded)\s+(?:\w+\s+){0,2}(?:leaf|image|photo|picture)|"
    r"this potato|this tomato|this plant|detected in|yolo model detected|bounding box|"
    r"segmentation overlay|identify disease|diagnose this|what disease|disease detected|"
    r"inspect this image|analyze this image|explain the detected)\b",
    re.IGNORECASE,
)
_RAG_EXEC_RE = re.compile(
    r"\b(uploaded document|uploaded pdf|my uploaded pdf|this pdf|my pdf|my documents|"
    r"these documents|from the document|summarize (?:this|the|my)?\s*(?:uploaded\s+)?(?:document|pdf)|"
    r"based on the document|cite sources|rag)\b",
    re.IGNORECASE,
)
_DECISION_RE = re.compile(
    r"\b(what should .* do next|what actions?|actions? should|next steps|recommend|recommendations?|"
    r"decision support|compare alternatives|trade-?offs?|action plan|what action|risks? and limitations?|"
    r"mitigate|strategy|should we|business do next)\b",
    re.IGNORECASE,
)
_MULTIMODAL_RE = re.compile(
    r"\b(combine|overall findings|all modules|cross-?module|together|multimodal|"
    r"dataset.*and.*(image|sentiment|text|prediction)|"
    r"(image|vision).*and.*(dataset|prediction|ml))\b",
    re.IGNORECASE,
)
_VAGUE_ONLY_RE = re.compile(
    r"^\s*(analyze|check|run|help|do it|process this|explain this|tell me)\s*\.?\s*$",
    re.IGNORECASE,
)


@dataclass
class RoutingDecision:
    mode: str
    intent: str
    is_conceptual: bool
    requires_execution: bool
    target_modules: List[str] = field(default_factory=list)
    confidence: float = 0.9
    needs_clarification: bool = False
    clarification_prompt: Optional[str] = None
    reason: str = ""
    router_source: str = "deterministic_intent_classifier"


def extract_inline_text_payload(query: str) -> Optional[str]:
    """Extract inline review/passage text supplied after a colon or inside quotes."""
    if not query or not query.strip():
        return None
    # Check quoted text >= 18 chars
    quoted = re.findall(r'["\u201c]([^"\u201d]{18,})["\u201d]', query)
    if quoted:
        return " ".join(q.strip() for q in quoted)
    # Check single-quoted >= 18 chars
    squoted = re.findall(r"'([^']{18,})'", query)
    if squoted:
        return " ".join(q.strip() for q in squoted)
    # Check text after colon (e.g., "Analyze the sentiment of this review: Great service!")
    if ":" in query:
        after = query.split(":", 1)[1].strip()
        if len(after) >= 15:
            return after
    return None


def _llm_refine_intent(
    query: str,
    llm_classifier_fn: Callable[[str], str],
    base_decision: RoutingDecision,
) -> Optional[RoutingDecision]:
    """Optional structured LLM intent disambiguation when deterministic routing is low-confidence."""
    prompt = (
        "Classify the user query into ONE intent from: "
        f"{list(INTENT_CATEGORIES)}.\n"
        "Respond strictly with compact JSON: "
        '{"intent":"<category>","is_conceptual":true|false,"target_modules":["data_science"|"machine_learning"|"nlp"|"computer_vision"|"rag"|"decision_support"]}.\n'
        f"Query: {query}"
    )
    try:
        raw = llm_classifier_fn(prompt)
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return None
        parsed = json.loads(match.group(0))
        intent = str(parsed.get("intent", "")).strip()
        if intent not in INTENT_CATEGORIES:
            return None
        is_conc = bool(parsed.get("is_conceptual", base_decision.is_conceptual))
        mods = [
            m for m in parsed.get("target_modules", [])
            if m in {"data_science", "machine_learning", "nlp", "computer_vision", "rag", "decision_support"}
        ]
        if is_conc:
            mods = []
        return RoutingDecision(
            mode=base_decision.mode,
            intent=intent,
            is_conceptual=is_conc,
            requires_execution=bool(mods) and not is_conc,
            target_modules=mods,
            confidence=0.88,
            reason=f"LLM-assisted intent routing classified '{intent}'.",
            router_source="llm_intent_classifier",
        )
    except Exception:
        return None


def classify_query_intent(
    query: str,
    mode: str = "auto",
    has_dataset: bool = False,
    has_model: bool = False,
    has_image: bool = False,
    has_rag_docs: bool = False,
    has_nlp_result: bool = False,
    has_vision_result: bool = False,
    has_decision_report: bool = False,
    selected_modules: Optional[Sequence[str]] = None,
    inline_text: Optional[str] = None,
    llm_classifier_fn: Optional[Callable[[str], str]] = None,
) -> RoutingDecision:
    """Classify user query into an intent category and select modules to execute/attach."""
    norm_mode = (mode or "auto").strip().lower()
    if norm_mode not in ASSISTANT_MODES:
        norm_mode = "auto"

    q = (query or "").strip()
    explicit_mods = [
        m.strip().lower()
        for m in (selected_modules or [])
        if m and m.strip().lower() in {"data_science", "machine_learning", "nlp", "computer_vision", "rag", "decision_support"}
    ]
    extracted_text = (inline_text or "").strip() or extract_inline_text_payload(q)
    has_workspace_ref = bool(_WORKSPACE_REF_RE.search(q))
    looks_conceptual = bool(_CONCEPTUAL_PREFIXES.search(q)) and not has_workspace_ref

    # 1. Explicit General AI mode: never touch workspace context
    if norm_mode == "general_ai":
        intent = (
            "programming_technical"
            if _PROGRAMMING_RE.search(q)
            else (
                "data_science"
                if _DS_CONCEPT_RE.search(q)
                else (
                    "machine_learning"
                    if _ML_CONCEPT_RE.search(q)
                    else (
                        "nlp"
                        if _NLP_CONCEPT_RE.search(q)
                        else (
                            "computer_vision"
                            if _CV_CONCEPT_RE.search(q)
                            else (
                                "business_intelligence"
                                if _BI_CONCEPT_RE.search(q)
                                else "general_knowledge"
                            )
                        )
                    )
                )
            )
        )
        return RoutingDecision(
            mode="general_ai",
            intent=intent,
            is_conceptual=True,
            requires_execution=False,
            target_modules=[],
            confidence=0.95,
            reason="General AI mode selected; answering directly without attaching workspace context.",
        )

    # 2. Ambiguous / empty-context query check
    if _VAGUE_ONLY_RE.match(q) and not any(
        (has_dataset, has_model, has_image, has_rag_docs, has_nlp_result, has_vision_result, bool(extracted_text), bool(explicit_mods))
    ):
        return RoutingDecision(
            mode=norm_mode,
            intent="general_knowledge",
            is_conceptual=False,
            requires_execution=False,
            target_modules=[],
            confidence=0.4,
            needs_clarification=True,
            clarification_prompt=(
                "Could you clarify what you would like to analyze or learn? "
                "You can ask a general question, upload a CSV/image/document, or paste text to analyze."
            ),
            reason="Query is too ambiguous with no active workspace inputs.",
        )

    # 3. Explicit manual modes (respect user selection, still distinguish pure conceptual questions)
    if norm_mode != "auto":
        if norm_mode == "cross_module":
            mods = explicit_mods or [
                m
                for m, avail in [
                    ("data_science", has_dataset),
                    ("machine_learning", has_model),
                    ("nlp", has_nlp_result or bool(extracted_text)),
                    ("computer_vision", has_vision_result or has_image),
                    ("rag", has_rag_docs),
                    ("decision_support", has_decision_report or has_dataset or has_model or has_vision_result),
                ]
                if avail
            ]
            return RoutingDecision(
                mode="cross_module",
                intent="multimodal_analysis",
                is_conceptual=False,
                requires_execution=bool(mods),
                target_modules=mods,
                confidence=0.95,
                reason="Cross-Module Intelligence mode combining selected/available modules.",
            )

        if norm_mode == "decision_support":
            mods = explicit_mods or [
                m
                for m, avail in [
                    ("data_science", has_dataset),
                    ("machine_learning", has_model),
                    ("nlp", has_nlp_result or bool(extracted_text)),
                    ("computer_vision", has_vision_result or has_image),
                    ("decision_support", True),
                ]
                if avail
            ]
            if "decision_support" not in mods:
                mods.append("decision_support")
            return RoutingDecision(
                mode="decision_support",
                intent="decision_support",
                is_conceptual=False,
                requires_execution=True,
                target_modules=mods,
                confidence=0.95,
                reason="Decision Support mode synthesizing evidence, alternatives, risks, and recommendations.",
            )

        if norm_mode == "document_rag":
            return RoutingDecision(
                mode="document_rag",
                intent="document_rag",
                is_conceptual=False,
                requires_execution=True,
                target_modules=["rag"],
                confidence=0.95,
                reason="Document AI / RAG mode querying indexed FAISS document passages.",
            )

        # Domain-specific assistant modes (data_science, machine_learning, nlp, computer_vision)
        mode_to_mod = {
            "data_science": "data_science",
            "machine_learning": "machine_learning",
            "nlp": "nlp",
            "computer_vision": "computer_vision",
        }
        mod_key = mode_to_mod[norm_mode]
        has_input_for_mod = {
            "data_science": has_dataset,
            "machine_learning": has_model or has_dataset,
            "nlp": has_nlp_result or bool(extracted_text),
            "computer_vision": has_vision_result or has_image,
        }[mod_key]

        if looks_conceptual and not has_image and not extracted_text:
            return RoutingDecision(
                mode=norm_mode,
                intent=_MODE_TO_DEFAULT_INTENT[norm_mode],
                is_conceptual=True,
                requires_execution=False,
                target_modules=[],
                confidence=0.9,
                reason=f"Conceptual {norm_mode} question answered directly without forcing workspace execution.",
            )

        return RoutingDecision(
            mode=norm_mode,
            intent=_MODE_TO_DEFAULT_INTENT[norm_mode],
            is_conceptual=not has_input_for_mod,
            requires_execution=has_input_for_mod,
            target_modules=[mod_key] if has_input_for_mod else [],
            confidence=0.92,
            reason=f"Targeted {norm_mode} assistant mode.",
        )

    # 4. AUTO MODE: Multi-signal intent routing
    # 4a. Direct attachments provided on this request
    if has_image:
        if _DECISION_RE.search(q):
            mods = ["computer_vision", "decision_support"]
            if has_dataset:
                mods.append("data_science")
            if has_model:
                mods.append("machine_learning")
            return RoutingDecision(
                mode="auto",
                intent="decision_support",
                is_conceptual=False,
                requires_execution=True,
                target_modules=mods,
                confidence=0.93,
                reason="Image attachment paired with decision/recommendation query.",
            )
        if _MULTIMODAL_RE.search(q) or (has_dataset and "dataset" in q.lower()):
            return RoutingDecision(
                mode="auto",
                intent="multimodal_analysis",
                is_conceptual=False,
                requires_execution=True,
                target_modules=[m for m, ok in [("computer_vision", True), ("data_science", has_dataset), ("machine_learning", has_model)] if ok],
                confidence=0.92,
                reason="Image combined with multimodal/dataset request.",
            )
        return RoutingDecision(
            mode="auto",
            intent="computer_vision",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["computer_vision"],
            confidence=0.96,
            reason="Uploaded image routed to Computer Vision pipeline.",
        )

    if extracted_text and (_NLP_EXEC_RE.search(q) or not has_workspace_ref):
        return RoutingDecision(
            mode="auto",
            intent="nlp",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["nlp"],
            confidence=0.93,
            reason="Inline text payload detected for live NLP execution.",
        )

    # 4b. Cross-module synthesis request (never override pure conceptual questions with passive checkboxes)
    if _MULTIMODAL_RE.search(q) or (len(explicit_mods) >= 2 and has_workspace_ref and not looks_conceptual):
        detected_cross: List[str] = []
        if has_dataset and ("data_science" in explicit_mods or not explicit_mods or "dataset" in q.lower()):
            detected_cross.append("data_science")
        if has_model and ("machine_learning" in explicit_mods or not explicit_mods or re.search(r"\b(ml|model|prediction)\b", q, re.I)):
            detected_cross.append("machine_learning")
        if has_nlp_result and ("nlp" in explicit_mods or not explicit_mods or re.search(r"\b(nlp|sentiment|text)\b", q, re.I)):
            detected_cross.append("nlp")
        if (has_vision_result or has_image) and ("computer_vision" in explicit_mods or not explicit_mods or re.search(r"\b(vision|image|leaf|disease)\b", q, re.I)):
            detected_cross.append("computer_vision")
        if has_decision_report or _DECISION_RE.search(q) or "decision_support" in explicit_mods:
            detected_cross.append("decision_support")
        mods = detected_cross or explicit_mods
        return RoutingDecision(
            mode="auto",
            intent="multimodal_analysis",
            is_conceptual=False,
            requires_execution=bool(mods),
            target_modules=mods,
            confidence=0.92,
            reason="Cross-module keywords or workspace multimodal selection detected.",
        )

    # 4c. Pure conceptual / general knowledge / programming questions (DO NOT attach datasets)
    if looks_conceptual:
        if _PROGRAMMING_RE.search(q):
            intent = "programming_technical"
        elif _DS_CONCEPT_RE.search(q):
            intent = "data_science"
        elif _ML_CONCEPT_RE.search(q):
            intent = "machine_learning"
        elif _NLP_CONCEPT_RE.search(q):
            intent = "nlp"
        elif _CV_CONCEPT_RE.search(q):
            intent = "computer_vision"
        elif _BI_CONCEPT_RE.search(q):
            intent = "business_intelligence"
        else:
            intent = "general_knowledge"
        return RoutingDecision(
            mode="auto",
            intent=intent,
            is_conceptual=True,
            requires_execution=False,
            target_modules=[],
            confidence=0.94,
            reason=f"Conceptual '{intent}' question routed to General LLM without workspace context.",
        )

    # 4d. Specific execution intents
    if _RAG_EXEC_RE.search(q):
        return RoutingDecision(
            mode="auto",
            intent="document_rag",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["rag"],
            confidence=0.92,
            reason="Document-grounded question routed to FAISS RAG pipeline.",
        )

    if _CV_EXEC_RE.search(q):
        return RoutingDecision(
            mode="auto",
            intent="computer_vision",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["computer_vision"],
            confidence=0.91,
            reason="Visual inspection/plant-disease query routed to Computer Vision.",
        )

    if _NLP_EXEC_RE.search(q):
        return RoutingDecision(
            mode="auto",
            intent="nlp",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["nlp"],
            confidence=0.9,
            reason="Text analysis query routed to NLP pipeline.",
        )

    if _ML_COMPARE_OR_EXPLAIN_RE.search(q):
        mods = ["machine_learning"]
        if has_dataset and "dataset" in q.lower():
            mods.append("data_science")
        return RoutingDecision(
            mode="auto",
            intent="machine_learning",
            is_conceptual=False,
            requires_execution=True,
            target_modules=mods,
            confidence=0.91,
            reason="ML model evaluation/comparison query routed to Machine Learning service.",
        )

    if _PREDICT_EXEC_RE.search(q) and (has_model or has_dataset or has_workspace_ref):
        return RoutingDecision(
            mode="auto",
            intent="prediction_forecasting",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["machine_learning"],
            confidence=0.89,
            reason="Prediction/forecasting request routed to trained ML inference.",
        )

    if _DECISION_RE.search(q) and (has_dataset or has_model or has_nlp_result or has_vision_result or has_decision_report or has_workspace_ref):
        mods = explicit_mods or [
            m
            for m, avail in [
                ("data_science", has_dataset),
                ("machine_learning", has_model),
                ("nlp", has_nlp_result),
                ("computer_vision", has_vision_result),
                ("decision_support", True),
            ]
            if avail
        ]
        if "decision_support" not in mods:
            mods.append("decision_support")
        return RoutingDecision(
            mode="auto",
            intent="decision_support",
            is_conceptual=False,
            requires_execution=True,
            target_modules=mods,
            confidence=0.9,
            reason="Recommendation/action query routed to Decision Support layer.",
        )

    if _DATASET_EXEC_RE.search(q):
        return RoutingDecision(
            mode="auto",
            intent="dataset_analysis",
            is_conceptual=False,
            requires_execution=True,
            target_modules=["data_science"],
            confidence=0.92,
            reason="Dataset-specific query routed to Data Science EDA context.",
        )

    # 4e. Explicit user-selected modules when question doesn't look general
    if explicit_mods and has_workspace_ref:
        return RoutingDecision(
            mode="auto",
            intent="multimodal_analysis" if len(explicit_mods) > 1 else explicit_mods[0],
            is_conceptual=False,
            requires_execution=True,
            target_modules=explicit_mods,
            confidence=0.82,
            reason="User explicitly attached workspace modules for this query.",
        )

    # 4f. Optional LLM fallback router for ambiguous queries, else General AI default
    base = RoutingDecision(
        mode="auto",
        intent=(
            "programming_technical"
            if _PROGRAMMING_RE.search(q)
            else ("business_intelligence" if _BI_CONCEPT_RE.search(q) else "general_knowledge")
        ),
        is_conceptual=True,
        requires_execution=False,
        target_modules=[],
        confidence=0.72,
        reason="No workspace execution requested; routed directly to General AI.",
    )
    if llm_classifier_fn is not None and len(q.split()) >= 4:
        refined = _llm_refine_intent(q, llm_classifier_fn, base)
        if refined is not None:
            return refined
    return base
