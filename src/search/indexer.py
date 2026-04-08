"""BM25 search indexer."""

import json
import math
import re
from pathlib import Path
from collections import defaultdict
from rich.console import Console

console = Console()

# Common English stopwords
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "has", "have", "he", "her", "his", "if", "in", "is", "it", "its",
    "of", "on", "or", "she", "that", "the", "to", "was", "were", "will", "with"
}


def tokenize(text: str) -> list[str]:
    """Tokenize text for indexing."""
    # Convert to lowercase
    text = text.lower()
    # Remove markdown syntax
    text = re.sub(r"[#\[\](){}*_`~\-]", " ", text)
    # Split on whitespace
    tokens = text.split()
    # Remove stopwords and filter
    return [t for t in tokens if t and len(t) > 2 and t not in STOPWORDS]


class SearchResult:
    """A search result."""

    def __init__(self, filepath: str, score: float, title: str, snippet: str):
        self.filepath = filepath
        self.score = score
        self.title = title
        self.snippet = snippet

    def __repr__(self):
        return f"SearchResult(score={self.score:.2f}, title={self.title!r})"


class WikiIndex:
    """BM25 search index for wiki articles."""

    def __init__(self):
        """Initialize index."""
        self.documents = {}  # filepath -> {title, word_count, snippet}
        self.terms = defaultdict(list)  # term -> [{doc, tf}]
        self.doc_count = 0
        self.avg_doc_length = 0

    def build(self, wiki_dir: Path) -> None:
        """Scan all .md files in wiki/ and build index."""
        self.documents = {}
        self.terms = defaultdict(list)

        articles_dir = wiki_dir / "articles"
        if not articles_dir.exists():
            return

        doc_lengths = []

        for article_file in articles_dir.glob("*.md"):
            with open(article_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Extract title from front matter
            title_match = re.search(r'title:\s*["\']?([^"\'\n]+)["\']?', content)
            title = title_match.group(1) if title_match else article_file.stem

            # Get relative path for storage
            rel_path = str(article_file.relative_to(wiki_dir))

            # Tokenize content
            tokens = tokenize(content)
            word_count = len(tokens)
            doc_lengths.append(word_count)

            # Extract snippet (first 200 chars of content, not including front matter)
            content_start = content.find("\n---\n")
            if content_start > 0:
                content_start += 5  # Skip second ---
            else:
                content_start = 0
            snippet = content[content_start:content_start + 200].strip()

            # Store document metadata
            self.documents[rel_path] = {
                "title": title,
                "word_count": word_count,
                "snippet": snippet,
            }

            # Build term index with term frequency
            term_counts = defaultdict(int)
            for token in tokens:
                term_counts[token] += 1

            for term, tf in term_counts.items():
                self.terms[term].append({"doc": rel_path, "tf": tf})

        # Calculate averages
        self.doc_count = len(self.documents)
        if doc_lengths:
            self.avg_doc_length = sum(doc_lengths) / len(doc_lengths)

    def save(self, path: Path) -> None:
        """Persist index to disk as JSON."""
        index_data = {
            "documents": self.documents,
            "terms": {term: docs for term, docs in self.terms.items()},
            "doc_count": self.doc_count,
            "avg_doc_length": self.avg_doc_length,
        }

        with open(path, "w") as f:
            json.dump(index_data, f, indent=2)

    def load(self, path: Path) -> None:
        """Load persisted index from disk."""
        if not path.exists():
            return

        with open(path, "r") as f:
            index_data = json.load(f)

        self.documents = index_data.get("documents", {})
        self.terms = defaultdict(list)
        for term, docs in index_data.get("terms", {}).items():
            self.terms[term] = docs

        self.doc_count = index_data.get("doc_count", 0)
        self.avg_doc_length = index_data.get("avg_doc_length", 0)

    def is_stale(self, wiki_dir: Path) -> bool:
        """Check if any wiki files are newer than the saved index."""
        articles_dir = wiki_dir / "articles"
        if not articles_dir.exists():
            return False

        index_time = 0  # Will be set if we implement index file tracking

        for article_file in articles_dir.glob("*.md"):
            if article_file.stat().st_mtime > index_time:
                return True

        return False
