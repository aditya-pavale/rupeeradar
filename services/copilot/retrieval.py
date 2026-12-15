"""Playbook retrieval: Ollama embeddings when available, TF-IDF otherwise."""
import pathlib, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

DIR = pathlib.Path(__file__).parent / "playbooks"


def load_docs():
    return {p.name.split("-")[0] + "-" + p.name.split("-")[1]: p.read_text() for p in sorted(DIR.glob("PB-*.md"))}


class Retriever:
    def __init__(self, embed=None):
        self.docs = load_docs()
        self.ids = list(self.docs)
        self.embed = embed  # callable(list[str]) -> np.ndarray, or None
        texts = list(self.docs.values())
        if embed:
            self.M = self._norm(np.asarray(embed(texts)))
        else:
            self.tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(texts)
            self.M = self.tfidf.transform(texts)

    @staticmethod
    def _norm(a):
        return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)

    def search(self, query: str, k: int = 3):
        if self.embed:
            sims = self.M @ self._norm(np.asarray(self.embed([query])))[0]
        else:
            sims = (self.M @ self.tfidf.transform([query]).T).toarray().ravel()
        top = np.argsort(-sims)[:k]
        return [{"id": self.ids[i], "score": round(float(sims[i]), 3), "text": self.docs[self.ids[i]]} for i in top if sims[i] > 0]
