"""BM25 search engine."""

import math
from src.search.indexer import tokenize, SearchResult, WikiIndex


class BM25Engine:
    """BM25 search engine."""

    def __init__(self, index: WikiIndex, k1: float = 1.2, b: float = 0.75):
        """Initialize search engine.

        Args:
            index: WikiIndex to search over
            k1: BM25 parameter (term saturation)
            b: BM25 parameter (length normalization)
        """
        self.index = index
        self.k1 = k1
        self.b = b

    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        """Search using BM25.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List of SearchResult objects ranked by score
        """
        # Tokenize query
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        # Score documents
        scores = {}
        for doc_path in self.index.documents.keys():
            score = self._score_document(query_tokens, doc_path)
            if score > 0:
                scores[doc_path] = score

        # Sort by score
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        # Convert to SearchResult objects
        results = []
        for doc_path, score in ranked[:top_k]:
            doc_info = self.index.documents[doc_path]
            result = SearchResult(
                filepath=doc_path,
                score=score,
                title=doc_info["title"],
                snippet=doc_info["snippet"],
            )
            results.append(result)

        return results

    def _score_document(self, query_tokens: list[str], doc_path: str) -> float:
        """Score a document using BM25."""
        score = 0.0
        doc_length = self.index.documents[doc_path]["word_count"]

        for term in query_tokens:
            # Get term frequency in document
            tf = 0
            for entry in self.index.terms.get(term, []):
                if entry["doc"] == doc_path:
                    tf = entry["tf"]
                    break

            if tf == 0:
                continue

            # Calculate IDF
            df = len(self.index.terms.get(term, []))
            idf = math.log((self.index.doc_count - df + 0.5) / (df + 0.5) + 1)

            # BM25 formula
            normalized_tf = (
                (self.k1 + 1) * tf
            ) / (
                self.k1 * (1 - self.b + self.b * (doc_length / self.index.avg_doc_length))
                + tf
            )

            score += idf * normalized_tf

        return score
