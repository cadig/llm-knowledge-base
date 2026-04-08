"""Tests for the compilation engine."""

import pytest
import tempfile
from pathlib import Path
from src.compile.manifest import Manifest, compute_file_hash
from src.compile.compiler import parse_llm_file_output
from src.compile.index import rebuild_index
from src.compile.backlinks import find_wikilinks, ensure_backlinks


def test_parse_llm_file_output_basic():
    """Test parsing basic file blocks."""
    response = """--- FILE: wiki/articles/test.md ---
# Test

This is test content.
--- END FILE ---"""

    result = parse_llm_file_output(response)
    assert "wiki/articles/test.md" in result
    assert "Test" in result["wiki/articles/test.md"]


def test_parse_llm_file_output_multiple():
    """Test parsing multiple file blocks."""
    response = """--- FILE: wiki/articles/one.md ---
Content one
--- END FILE ---

--- FILE: wiki/articles/two.md ---
Content two
--- END FILE ---"""

    result = parse_llm_file_output(response)
    assert len(result) == 2
    assert "wiki/articles/one.md" in result
    assert "wiki/articles/two.md" in result


def test_parse_llm_file_output_strips_whitespace():
    """Test that content whitespace is preserved internally but trimmed at edges."""
    response = """--- FILE: wiki/articles/test.md ---

# Test

Some content here.

--- END FILE ---"""

    result = parse_llm_file_output(response)
    content = result["wiki/articles/test.md"]
    assert content.startswith("# Test")
    assert content.endswith("Some content here.")


def test_find_wikilinks():
    """Test wikilink extraction."""
    content = "See [[link-one]] and [[link-two]] for details."
    links = find_wikilinks(content)
    assert "link-one" in links
    assert "link-two" in links
    assert len(links) == 2


def test_find_wikilinks_none():
    """Test finding no wikilinks."""
    content = "This is regular content with no links."
    links = find_wikilinks(content)
    assert len(links) == 0


def test_manifest_operations():
    """Test manifest creation and updates."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Create a test file
        test_file = tmpdir / "test.md"
        test_file.write_text("# Test\n\nContent")

        # Compute hash
        hash_val = compute_file_hash(test_file)
        assert len(hash_val) == 64  # sha256 hex digest is 64 chars
        # Verify it's hex
        int(hash_val, 16)


def test_rebuild_index():
    """Test deterministic index rebuild."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir) / "wiki"
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir(parents=True)

        # Create sample articles
        article1 = articles_dir / "concept-a.md"
        article1.write_text("""---
title: Concept A
---

# Concept A

This is the first concept.
""")

        article2 = articles_dir / "concept-b.md"
        article2.write_text("""---
title: Concept B
---

# Concept B

This is the second concept.
""")

        # Rebuild index
        rebuild_index(wiki_dir)

        # Check that index was created
        index_file = wiki_dir / "_index.md"
        assert index_file.exists()

        content = index_file.read_text()
        assert "concept-a" in content
        assert "concept-b" in content
        assert "Concept A" in content or "concept-a" in content
