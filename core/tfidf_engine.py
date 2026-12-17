"""Векторизатор TF-IDF и косинусное ранжирование (модули s5, s6)."""
import math
from typing import Any, Dict, List, Tuple

from utils.text_processing import preprocess_text


_TERM_ALIASES: Dict[str, List[str]] = {
    "впн": ["vpn"],
    "vpn": ["впн"],
    "двухфакторн": ["2fa"],
    "2fa": ["двухфакторн"],
}


def _expand_tokens(tokens: List[str]) -> List[str]:
    expanded: List[str] = []
    for tok in tokens:
        expanded.append(tok)
        for alias in _TERM_ALIASES.get(tok, []):
            expanded.append(alias)
    return expanded


class TfidfEngine:
    def __init__(self) -> None:
        self.vocab: List[str] = []
        self.idf: Dict[str, float] = {}
        self.doc_vectors: Dict[str, Dict[str, float]] = {}
        self.question_vectors: Dict[str, Dict[str, float]] = {}

    def _build_norm_vec(self, toks: List[str]) -> Dict[str, float]:
        if not toks or not self.idf:
            return {}
        tf: Dict[str, float] = {}
        for term in toks:
            if term in self.idf:
                tf[term] = tf.get(term, 0.0) + 1.0
        if not tf:
            return {}
        length = float(sum(tf.values()))
        vec = {term: (cnt / length) * self.idf[term] for term, cnt in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm > 0:
            vec = {term: v / norm for term, v in vec.items()}
        return vec

    def fit(self, faq_items: List[Dict[str, Any]]) -> None:
        n_docs = max(1, len(faq_items))
        doc_tokens: Dict[str, List[str]] = {}
        q_tokens: Dict[str, List[str]] = {}
        df: Dict[str, int] = {}

        for item in faq_items:
            fid = item["id"]
            q_toks = _expand_tokens(preprocess_text(item.get("question", "")))
            full_text = (
                f"{item.get('topic', '')} "
                f"{item.get('question', '')} {item.get('question', '')} "
                f"{item.get('answer', '')}"
            )
            toks = _expand_tokens(preprocess_text(full_text))
            doc_tokens[fid] = toks
            q_tokens[fid] = q_toks
            for term in set(toks):
                df[term] = df.get(term, 0) + 1

        self.vocab = sorted(df.keys())
        self.idf = {
            term: math.log((1.0 + n_docs) / (1.0 + count)) + 1.0
            for term, count in df.items()
        }

        self.doc_vectors = {}
        self.question_vectors = {}
        for fid, toks in doc_tokens.items():
            if not toks:
                self.doc_vectors[fid] = {}
                self.question_vectors[fid] = {}
                continue
            tf: Dict[str, float] = {}
            for term in toks:
                tf[term] = tf.get(term, 0.0) + 1.0
            length = float(len(toks))
            vec = {term: (cnt / length) * self.idf[term] for term, cnt in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values()))
            if norm > 0:
                vec = {term: v / norm for term, v in vec.items()}
            self.doc_vectors[fid] = vec

            q_tf: Dict[str, float] = {}
            for term in q_tokens[fid]:
                q_tf[term] = q_tf.get(term, 0.0) + 1.0
            if q_tf:
                q_len = float(sum(q_tf.values()))
                q_vec = {term: (cnt / q_len) * self.idf[term] for term, cnt in q_tf.items()}
                q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
                if q_norm > 0:
                    q_vec = {term: v / q_norm for term, v in q_vec.items()}
                self.question_vectors[fid] = q_vec
            else:
                self.question_vectors[fid] = {}

    def transform_query(self, query_text: str) -> Dict[str, float]:
        toks = _expand_tokens(preprocess_text(query_text))
        return self._build_norm_vec(toks)

    @staticmethod
    def cosine(v1: Dict[str, float], v2: Dict[str, float]) -> float:
        if not v1 or not v2:
            return 0.0
        if len(v1) > len(v2):
            v1, v2 = v2, v1
        return sum(val * v2[k] for k, val in v1.items() if k in v2)

    def rank(
        self,
        query_text: str,
        faq_items: List[Dict[str, Any]],
        weights: Dict[str, float],
        top_k: int = 3,
    ) -> List[Tuple[Dict[str, Any], float, float]]:
        q_vec = self.transform_query(query_text)
        scored: List[Tuple[Dict[str, Any], float, float]] = []
        for item in faq_items:
            fid = item["id"]
            doc_sim = self.cosine(q_vec, self.doc_vectors.get(fid, {}))
            q_sim = self.cosine(q_vec, self.question_vectors.get(fid, {}))
            sim = 0.65 * doc_sim + 0.35 * q_sim
            w = float(weights.get(fid, item.get("weight", 1.0)))
            conf = min(1.0, sim * w)
            scored.append((item, conf, sim))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
