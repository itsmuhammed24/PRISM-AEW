from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np

from prism_aew.core.logging import log
from prism_aew.ml.embedder import Embedder


DEFAULT_ANCHORS: Dict[str, List[str]] = {
    "env": [
        "oil spill", "water pollution", "deforestation", "illegal logging",
        "environmental damage", "toxic waste", "air pollution"
    ],
    "social": [
        "protest", "community opposition", "resettlement", "forced displacement",
        "labor dispute", "worker strike", "human rights abuse"
    ],
    "reputation": [
        "public outrage", "media scandal", "boycott", "lawsuit",
        "allegations", "controversy"
    ],
    "integrity": [
        "corruption", "bribery", "fraud", "kickbacks",
        "money laundering", "conflict of interest"
    ],
}


def _cosine_sim_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    # a: (n, d), b: (m, d) – assume normalized
    return a @ b.T


@dataclass
class RiskScorer:
    embedder: Embedder
    anchors: Dict[str, List[str]]
    _anchor_embs: Dict[str, np.ndarray] | None = None

    def _prepare(self) -> None:
        if self._anchor_embs is not None:
            return
        self._anchor_embs = {}
        for risk, phrases in self.anchors.items():
            embs = self.embedder.embed(phrases)
            self._anchor_embs[risk] = embs
        log.info("risk_anchors_ready", risks=list(self._anchor_embs.keys()))

    def score(self, text_emb: np.ndarray) -> Dict[str, float]:
        """
        text_emb: (d,) normalized vector
        returns scores in [0,1] (cosine similarity clipped)
        """
        self._prepare()
        assert self._anchor_embs is not None

        scores: Dict[str, float] = {}
        v = text_emb.reshape(1, -1)
        for risk, a in self._anchor_embs.items():
            sims = _cosine_sim_matrix(v, a).flatten()  # (num_anchors,)
            s = float(np.max(sims))
            # map [-1,1] -> [0,1] but since normalized semantic vectors typically in [0,1], keep safe:
            s01 = max(0.0, min(1.0, (s + 1.0) / 2.0))
            scores[risk] = s01
        return scores
