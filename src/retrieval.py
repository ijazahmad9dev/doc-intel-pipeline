"""
Semantic Retrieval Module
Indexes document chunks with SentenceTransformers embeddings and uses FAISS
for fast approximate nearest-neighbour search.

Falls back to TF-IDF cosine similarity if SentenceTransformers is unavailable.
"""

import json
import os
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


# Chunk size for splitting long documents into searchable passages
CHUNK_SIZE = 300      # words per chunk
CHUNK_OVERLAP = 50    # overlapping words between consecutive chunks

# Default embedding model (small, fast, good quality)
DEFAULT_MODEL = "all-MiniLM-L6-v2"


def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping word-based chunks."""
    words = text.split()
    chunks = []
    step = max(1, size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i: i + size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks


class SemanticRetrieval:
    """
    Semantic search over a document collection.

    Primary backend  : SentenceTransformers + FAISS
    Fallback backend : TF-IDF cosine similarity (sklearn)
    """

    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self._model = None           # SentenceTransformer (lazy load)
        self._use_tfidf = False      # set True when ST unavailable

        # Storage for indexed data
        self._doc_names: List[str] = []       # parallel to chunks
        self._chunks: List[str] = []          # raw chunk texts
        self._index = None                    # faiss.Index or sklearn matrix
        self._vectorizer = None               # TfidfVectorizer (fallback)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def index_documents(self, documents: Dict[str, str]) -> None:
        """Build the search index from a {filename: text} dict."""
        self._doc_names = []
        self._chunks = []

        for doc_name, text in documents.items():
            doc_chunks = _chunk_text(text)
            self._chunks.extend(doc_chunks)
            self._doc_names.extend([doc_name] * len(doc_chunks))

        if not self._chunks:
            print("  [WARN] No text chunks to index.")
            return

        print(f"  Indexing {len(self._chunks)} chunk(s) from {len(documents)} document(s)...")
        self._build_index()
        print(f"  ✓ Index built ({self._backend_name()} backend).")

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[Tuple[str, float, str]]:
        """
        Search indexed documents.

        Returns list of (doc_name, score, snippet) sorted by relevance.
        """
        if not self._chunks:
            return []

        if self._use_tfidf:
            return self._tfidf_search(query, top_k)
        return self._faiss_search(query, top_k)

    def save_index(self, directory: str) -> None:
        """Persist the index and metadata to disk."""
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)

        meta = {
            "doc_names": self._doc_names,
            "chunks": self._chunks,
            "use_tfidf": self._use_tfidf,
            "model_name": self.model_name,
        }
        with open(path / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)

        if self._use_tfidf:
            with open(path / "tfidf.pkl", "wb") as f:
                pickle.dump(
                    {"vectorizer": self._vectorizer, "matrix": self._index}, f
                )
        else:
            import faiss
            faiss.write_index(self._index, str(path / "faiss.index"))

    def load_index(self, directory: str) -> None:
        """Load a previously saved index from disk."""
        path = Path(directory)

        with open(path / "meta.json", "r", encoding="utf-8") as f:
            meta = json.load(f)

        self._doc_names = meta["doc_names"]
        self._chunks = meta["chunks"]
        self._use_tfidf = meta["use_tfidf"]
        self.model_name = meta["model_name"]

        if self._use_tfidf:
            with open(path / "tfidf.pkl", "rb") as f:
                data = pickle.load(f)
            self._vectorizer = data["vectorizer"]
            self._index = data["matrix"]
        else:
            import faiss
            self._index = faiss.read_index(str(path / "faiss.index"))
            self._model = self._load_model()

    # ------------------------------------------------------------------
    # Index building
    # ------------------------------------------------------------------

    def _build_index(self) -> None:
        """Try FAISS + SentenceTransformers, fall back to TF-IDF."""
        try:
            self._build_faiss_index()
        except (ImportError, Exception) as exc:
            print(f"  [INFO] SentenceTransformers/FAISS unavailable ({exc}); using TF-IDF fallback.")
            self._build_tfidf_index()

    def _build_faiss_index(self) -> None:
        """Encode chunks with SentenceTransformers and build a FAISS index."""
        import faiss  # noqa: F401 — ImportError caught by caller

        model = self._load_model()
        embeddings = model.encode(
            self._chunks,
            batch_size=64,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        embeddings = embeddings.astype(np.float32)
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)  # Inner product (cosine on normalized vectors)
        index.add(embeddings)
        self._index = index
        self._use_tfidf = False

    def _build_tfidf_index(self) -> None:
        """Build a TF-IDF matrix as the search index."""
        from sklearn.feature_extraction.text import TfidfVectorizer

        vec = TfidfVectorizer(stop_words="english", max_features=20000)
        matrix = vec.fit_transform(self._chunks)
        self._vectorizer = vec
        self._index = matrix
        self._use_tfidf = True

    # ------------------------------------------------------------------
    # Search backends
    # ------------------------------------------------------------------

    def _faiss_search(self, query: str, top_k: int) -> List[Tuple[str, float, str]]:
        model = self._load_model()
        q_emb = model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype(np.float32)

        k = min(top_k * 3, len(self._chunks))  # retrieve extras for dedup
        scores, indices = self._index.search(q_emb, k)

        return self._deduplicate(scores[0], indices[0], top_k)

    def _tfidf_search(self, query: str, top_k: int) -> List[Tuple[str, float, str]]:
        from sklearn.metrics.pairwise import cosine_similarity

        q_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self._index)[0]
        top_indices = np.argsort(sims)[::-1][: top_k * 3]

        return self._deduplicate(sims[top_indices], top_indices, top_k)

    def _deduplicate(
        self,
        scores: np.ndarray,
        indices: np.ndarray,
        top_k: int,
    ) -> List[Tuple[str, float, str]]:
        """Return top-k unique (doc_name, score, snippet) entries."""
        seen_docs = set()
        results = []
        for score, idx in zip(scores, indices):
            if idx < 0 or idx >= len(self._chunks):
                continue
            doc_name = self._doc_names[idx]
            if doc_name in seen_docs:
                continue
            seen_docs.add(doc_name)
            snippet = self._make_snippet(self._chunks[idx])
            results.append((doc_name, float(score), snippet))
            if len(results) >= top_k:
                break
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _load_model(self):
        """Lazy-load the SentenceTransformer model."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def _backend_name(self) -> str:
        return "TF-IDF" if self._use_tfidf else "SentenceTransformers + FAISS"

    @staticmethod
    def _make_snippet(text: str, max_words: int = 25) -> str:
        """Return a short preview of a text chunk."""
        words = text.split()
        snippet = " ".join(words[:max_words])
        if len(words) > max_words:
            snippet += " ..."
        return snippet
