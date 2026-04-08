"""Tests for the search engine."""

import pytest
from pathlib import Path
import tempfile
from src.search.indexer import WikiIndex, tokenize
from src.search.engine import BM25Engine


def test_tokenize():
    """Test text tokenization."""
    text = "The quick brown fox jumps over the lazy dog"
    tokens = tokenize(text)
    # Should remove stopwords like "the", "over", "lazy"
    assert "quick" in tokens
    assert "brown" in tokens
    assert "fox" in tokens
    assert "the" not in tokens


def test_tokenize_removes_markdown():
    """Test that markdown syntax is removed."""
    text = "# Heading\n\n[[wikilink]] and **bold** text"
    tokens = tokenize(text)
    assert "heading" in tokens
    assert "wikilink" in tokens
    assert "bold" in tokens
    # Should not have markdown chars
    assert all("*" not in t and "#" not in t for t in tokens)


def test_build_index():
    """Test building an index."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir) / "wiki"
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir(parents=True)

        # Create test articles
        (articles_dir / "coffee-types.md").write_text("""---
title: Coffee Types
---

# Coffee Types

There are two main types of coffee: Arabica and Robusta.
""")

        (articles_dir / "arabica.md").write_text("""---
title: Arabica Coffee
---

# Arabica Coffee

Arabica is a high-quality coffee species known for complex flavors.
""")

        # Build index
        index = WikiIndex()
        index.build(articles_dir.parent)

        assert len(index.documents) == 2
        assert index.doc_count == 2
        assert "coffee" in index.terms
        assert "arabica" in index.terms


def test_search():
    """Test searching."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir) / "wiki"
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir(parents=True)

        # Create test articles
        (articles_dir / "espresso.md").write_text("""---
title: Espresso
---

# Espresso

Espresso is a concentrated coffee beverage.
""")

        (articles_dir / "drip.md").write_text("""---
title: Drip Coffee
---

# Drip Coffee

Drip coffee is made by pouring hot water over ground coffee.
""")

        # Build index and search
        index = WikiIndex()
        index.build(articles_dir.parent)
        engine = BM25Engine(index)

        # Search for "espresso"
        results = engine.search("espresso", top_k=10)
        assert len(results) > 0
        assert results[0].title == "Espresso"


def test_search_ranking():
    """Test that results are ranked correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir) / "wiki"
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir(parents=True)

        # Create articles with different relevance
        (articles_dir / "coffee-intro.md").write_text("""---
title: Introduction to Coffee
---

# Introduction

Coffee is a beverage.
""")

        (articles_dir / "coffee-guide.md").write_text("""---
title: Complete Coffee Guide
---

# Coffee Guide

This guide covers coffee brewing, coffee origins, coffee types, and coffee culture.
Coffee coffee coffee coffee coffee.
""")

        # Build and search
        index = WikiIndex()
        index.build(articles_dir.parent)
        engine = BM25Engine(index)

        results = engine.search("coffee", top_k=10)
        # The guide should rank higher (more mentions)
        assert results[0].title == "Complete Coffee Guide"


def test_search_no_results():
    """Test searching with no matches."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir) / "wiki"
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir(parents=True)

        (articles_dir / "test.md").write_text("""---
title: Test
---

# Test

Content about testing.
""")

        index = WikiIndex()
        index.build(articles_dir.parent)
        engine = BM25Engine(index)

        results = engine.search("nonexistent xyz", top_k=10)
        assert len(results) == 0
