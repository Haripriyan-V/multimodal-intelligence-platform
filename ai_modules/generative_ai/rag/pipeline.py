"""FAISS-backed Retrieval-Augmented Generation (RAG) pipeline for multi-document QA."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
import uuid

import faiss
import httpx
import numpy as np

from ai_modules.generative_ai.chatbots.assistant import _clean_markdown_response
from ai_modules.generative_ai.embeddings.embedder import TextEmbedder
from ai_modules.generative_ai.llm.provider import (
    BaseLLMProvider,
    ProviderConfigurationError,
    get_llm_provider,
)
from ai_modules.nlp.preprocessing.document_loader import extract_text_from_upload


@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    filename: str
    chunk_index: int
    text: str


def chunk_text(
    text: str,
    chunk_size: int = 550,
    overlap: int = 80,
) -> List[str]:
    """Split text into overlapping character chunks respecting word/sentence boundaries."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    step = max(chunk_size - overlap, 100)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            split_at = cleaned.rfind(" ", start + int(chunk_size * 0.5), end)
            if split_at > start:
                end = split_at
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start += step
    return chunks


class RagDocumentIndex:
    """In-memory + optional disk-persisted FAISS vector index over uploaded documents."""

    def __init__(
        self,
        storage_dir: Optional[Path] = None,
        embedding_model_name: Optional[str] = None,
        allow_embedding_download: bool = False,
    ):
        self.storage_dir = Path(storage_dir) if storage_dir else None
        self.embedder = TextEmbedder(
            model_name=embedding_model_name,
            allow_download=allow_embedding_download,
        )
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.chunks: List[DocumentChunk] = []
        self.index: Optional[faiss.IndexFlatIP] = None
        if self.storage_dir:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            self._load_from_disk()

    def _metadata_path(self) -> Optional[Path]:
        return self.storage_dir / "rag_chunks.json" if self.storage_dir else None

    def _faiss_path(self) -> Optional[Path]:
        return self.storage_dir / "rag_index.faiss" if self.storage_dir else None

    def _save_to_disk(self) -> None:
        if not self.storage_dir:
            return
        meta_path = self._metadata_path()
        faiss_path = self._faiss_path()
        payload = {
            "documents": self.documents,
            "chunks": [asdict(c) for c in self.chunks],
            "embedding_backend": self.embedder.backend_name,
        }
        if meta_path:
            meta_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if faiss_path and self.index is not None:
            faiss.write_index(self.index, str(faiss_path))

    def _load_from_disk(self) -> None:
        meta_path = self._metadata_path()
        if not meta_path or not meta_path.exists():
            return
        try:
            payload = json.loads(meta_path.read_text(encoding="utf-8"))
            self.documents = payload.get("documents", {})
            self.chunks = [DocumentChunk(**c) for c in payload.get("chunks", [])]
            if self.chunks:
                self._rebuild_index()
        except Exception:
            self.documents = {}
            self.chunks = []
            self.index = None

    def _rebuild_index(self) -> None:
        if not self.chunks:
            self.index = None
            return
        texts = [c.text for c in self.chunks]
        vectors = self.embedder.fit_and_embed_corpus(texts)
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)
        self.index = index

    def add_documents(
        self,
        items: Sequence[Tuple[str, str]],
        chunk_size: int = 550,
        overlap: int = 80,
    ) -> Dict[str, Any]:
        """Add pre-extracted (filename, text) documents to the FAISS index."""
        added_docs: List[Dict[str, Any]] = []
        for filename, text in items:
            if not text or not text.strip():
                raise ValueError(f"Document '{filename}' contains no readable text.")
            doc_id = f"doc_{uuid.uuid4().hex[:8]}"
            piece_texts = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
            for idx, piece in enumerate(piece_texts):
                self.chunks.append(
                    DocumentChunk(
                        chunk_id=f"{doc_id}_c{idx}",
                        doc_id=doc_id,
                        filename=filename,
                        chunk_index=idx,
                        text=piece,
                    )
                )
            doc_meta = {
                "doc_id": doc_id,
                "filename": filename,
                "chunk_count": len(piece_texts),
                "character_count": len(text),
                "indexed_at": datetime.now(timezone.utc).isoformat(),
            }
            self.documents[doc_id] = doc_meta
            added_docs.append(doc_meta)

        self._rebuild_index()
        self._save_to_disk()
        backend, fallback_reason = self.embedder.status()
        return {
            "added_documents": added_docs,
            "total_documents": len(self.documents),
            "total_chunks": len(self.chunks),
            "embedding_backend": backend,
            "embedding_fallback_reason": fallback_reason,
            "vector_store": "faiss:IndexFlatIP",
        }

    def add_uploaded_files(
        self,
        files: Sequence[Tuple[str, bytes]],
        chunk_size: int = 550,
        overlap: int = 80,
    ) -> Dict[str, Any]:
        """Extract text from multiple uploaded files (.txt, .md, .csv, .docx, .pdf) and index them."""
        if not files:
            raise ValueError("At least one document file must be provided.")
        extracted: List[Tuple[str, str]] = []
        for filename, raw_bytes in files:
            text, _ = extract_text_from_upload(filename, raw_bytes)
            extracted.append((filename, text))
        return self.add_documents(extracted, chunk_size=chunk_size, overlap=overlap)

    def list_documents(self) -> Dict[str, Any]:
        backend, fallback_reason = self.embedder.status()
        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.chunks),
            "embedding_backend": backend,
            "embedding_fallback_reason": fallback_reason,
            "vector_store": "faiss:IndexFlatIP",
            "documents": list(self.documents.values()),
        }

    def clear(self) -> Dict[str, Any]:
        self.documents = {}
        self.chunks = []
        self.index = None
        if self.storage_dir:
            for p in (self._metadata_path(), self._faiss_path()):
                if p and p.exists():
                    p.unlink(missing_ok=True)
        return {"cleared": True, "total_documents": 0, "total_chunks": 0}

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        min_score: float = 0.08,
    ) -> List[Dict[str, Any]]:
        """Retrieve top-K relevant document chunks from FAISS above minimum similarity."""
        if not query or not query.strip():
            raise ValueError("Query must be a non-empty string.")
        if self.index is None or not self.chunks:
            return []

        k = min(max(1, top_k), len(self.chunks))
        q_vec = self.embedder.embed_query(query.strip())
        scores, indices = self.index.search(q_vec, k)

        matches: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0].tolist(), indices[0].tolist()):
            if idx < 0 or idx >= len(self.chunks):
                continue
            sim = round(float(score), 4)
            if sim < min_score:
                continue
            chunk = self.chunks[idx]
            matches.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "filename": chunk.filename,
                    "chunk_index": chunk.chunk_index,
                    "similarity": sim,
                    "text": chunk.text,
                }
            )
        return matches

    def query(
        self,
        question: str,
        top_k: int = 4,
        min_score: float = 0.12,
        provider_name: str = "openai",
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        fallback_providers: Optional[Sequence[Tuple[str, str, Optional[str]]]] = None,
    ) -> Dict[str, Any]:
        """Retrieve grounded chunks and generate a cited answer (or honest refusal/key notice)."""
        if not self.chunks:
            raise ValueError("No documents have been uploaded to the RAG knowledge base yet.")

        sources = self.retrieve(question, top_k=top_k, min_score=min_score)
        backend, fallback_reason = self.embedder.status()

        if not sources:
            return {
                "status": "insufficient_evidence",
                "grounded": False,
                "question": question.strip(),
                "answer": (
                    "The uploaded documents do not contain sufficiently relevant evidence to answer this question."
                ),
                "sources": [],
                "embedding_backend": backend,
                "embedding_fallback_reason": fallback_reason,
                "vector_store": "faiss:IndexFlatIP",
                "provider_status": None,
            }

        context_blocks = "\n\n".join(
            f"[Source: {s['filename']} | chunk #{s['chunk_index']} | relevance={s['similarity']}]\n{s['text']}"
            for s in sources
        )
        system_prompt = (
            "You are a document-grounded question answering assistant. "
            "Answer the user's exact question clearly in clean Markdown (short headings and bullet points when helpful) "
            "using ONLY facts directly supported by the retrieved source excerpts below. "
            "Always cite source filenames in brackets such as [filename]. "
            "If the excerpts do not contain enough information to answer, explicitly say so and do NOT guess."
        )
        user_prompt = (
            f"Question: {question.strip()}\n\n"
            f"Retrieved Document Excerpts:\n{context_blocks}\n\n"
            "Provide a clear, accurate, concise answer grounded strictly in these excerpts with source citations."
        )

        candidates: List[Tuple[str, Optional[str], Optional[str]]] = [
            (provider_name, api_key, model_name)
        ]
        if fallback_providers:
            for fb_name, fb_key, fb_model in fallback_providers:
                if fb_name != provider_name:
                    candidates.append((fb_name, fb_key, fb_model))

        attempts: List[Dict[str, str]] = []
        last_unconfigured_status: Optional[Dict[str, Any]] = None
        last_error_msg = ""

        for p_name, p_key, p_model in candidates:
            provider: BaseLLMProvider = get_llm_provider(
                provider=p_name, api_key=p_key, model_name=p_model
            )
            p_status = provider.status()
            if not provider.is_configured():
                last_unconfigured_status = p_status
                attempts.append({"provider": p_name, "status": "not_configured"})
                continue
            try:
                llm_out = provider.generate(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    temperature=0.1,
                    max_tokens=800,
                )
                return {
                    "status": "completed",
                    "grounded": True,
                    "question": question.strip(),
                    "answer": _clean_markdown_response(llm_out["content"]),
                    "sources": sources,
                    "embedding_backend": backend,
                    "embedding_fallback_reason": fallback_reason,
                    "vector_store": "faiss:IndexFlatIP",
                    "provider_status": p_status,
                    "provider_attempts": attempts,
                    "usage": llm_out.get("usage", {}),
                }
            except (ProviderConfigurationError, httpx.HTTPError) as exc:
                last_error_msg = f"{p_name}: {exc}"
                attempts.append({"provider": p_name, "status": "error", "detail": str(exc)})

        best_excerpt = sources[0]
        if last_error_msg:
            return {
                "status": "provider_error",
                "grounded": True,
                "question": question.strip(),
                "answer": None,
                "retrieved_excerpt_preview": best_excerpt["text"],
                "sources": sources,
                "embedding_backend": backend,
                "embedding_fallback_reason": fallback_reason,
                "vector_store": "faiss:IndexFlatIP",
                "provider_status": last_unconfigured_status,
                "provider_attempts": attempts,
                "configuration_instructions": (
                    f"Retrieved {len(sources)} relevant source chunk(s), but LLM generation failed ({last_error_msg}). "
                    "Review your provider API key or credits in .env."
                ),
            }

        req_var = (
            last_unconfigured_status.get("required_env_var")
            if last_unconfigured_status
            else "OPENAI_API_KEY"
        )
        return {
            "status": "api_key_required",
            "grounded": True,
            "question": question.strip(),
            "answer": None,
            "retrieved_excerpt_preview": best_excerpt["text"],
            "sources": sources,
            "embedding_backend": backend,
            "embedding_fallback_reason": fallback_reason,
            "vector_store": "faiss:IndexFlatIP",
            "provider_status": last_unconfigured_status,
            "provider_attempts": attempts,
            "configuration_instructions": (
                f"Retrieved {len(sources)} relevant document chunk(s) from FAISS. "
                f"Configure {req_var} (or another supported LLM key) in .env to synthesize a full natural-language answer."
            ),
        }
