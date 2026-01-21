from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np

from prism_aew.core.config import settings
from prism_aew.core.logging import log


@dataclass
class Embedder:
    model_name: str
    _model: object | None = None

    def _load(self) -> None:
        if self._model is not None:
            return
        from sentence_transformers import SentenceTransformer  # lazy import

        log.info("embedder_load", model=self.model_name)
        self._model = SentenceTransformer(self.model_name)

    def embed(self, texts: List[str]) -> np.ndarray:
        self._load()
        assert self._model is not None
        emb = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(emb, dtype=np.float32)


def get_embedder() -> Embedder:
    model_name = getattr(settings, "embed_model", None) or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    return Embedder(model_name=model_name)
