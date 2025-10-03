from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import config
from excel_indexer import ExcelChunk


class TfidfRetriever:
	"""Simple TF-IDF retriever over row-level chunks."""

	def __init__(self, chunks: List[ExcelChunk]):
		self.chunks = chunks
		self.corpus = [c.text for c in chunks]
		self.vectorizer = TfidfVectorizer(stop_words="english")
		self.matrix = self.vectorizer.fit_transform(self.corpus) if self.corpus else None

	def retrieve(self, query: str, top_k: int = None) -> List[Tuple[int, float]]:
		if not self.corpus or self.matrix is None:
			return []
		k = top_k or config.TOP_K_RETRIEVAL
		qv = self.vectorizer.transform([query])
		scores = cosine_similarity(qv, self.matrix).ravel()
		idx_scores = sorted(list(enumerate(scores)), key=lambda x: x[1], reverse=True)
		return idx_scores[:k]
