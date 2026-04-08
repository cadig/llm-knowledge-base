"""Tests for linting."""

import pytest
from pathlib import Path
import tempfile
from src.lint.structural import (
    check_broken_links,
    check_orphan_articles,
    check_missing_index_entries,
    check_missing_front_matter,
    check_empty_articles,
)


def test_check_broken_links():
    """Test detection of broken links."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        # Create an article with a link to nonexistent article
        (articles_dir / "test.md").write_text("""---
title: Test
---

See [[nonexistent]] for more info.
""")

        issues = check_broken_links(wiki_dir)
        assert len(issues) == 1
        assert issues[0].check == "broken_link"
        assert "nonexistent" in issues[0].message


def test_check_broken_links_valid():
    """Test that valid links don't raise issues."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        (articles_dir / "test.md").write_text("""---
title: Test
---

See [[other]] for more.
""")

        (articles_dir / "other.md").write_text("""---
title: Other
---

Content.
""")

        issues = check_broken_links(wiki_dir)
        assert len(issues) == 0


def test_check_orphan_articles():
    """Test detection of orphaned articles."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        # Create article A that links to B
        (articles_dir / "a.md").write_text("""---
title: A
---

See [[b]].
""")

        # Create B (linked) and C (orphaned)
        (articles_dir / "b.md").write_text("# B")
        (articles_dir / "c.md").write_text("# C")

        issues = check_orphan_articles(wiki_dir)
        # C is orphaned
        assert any(issue.file == "articles/c.md" for issue in issues)


def test_check_missing_index_entries():
    """Test detection of articles not in index."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        # Create articles
        (articles_dir / "indexed.md").write_text("# Indexed")
        (articles_dir / "unindexed.md").write_text("# Unindexed")

        # Create index with only one
        (wiki_dir / "_index.md").write_text("- [[indexed]]")

        issues = check_missing_index_entries(wiki_dir)
        assert len(issues) == 1
        assert "unindexed" in issues[0].file


def test_check_missing_front_matter():
    """Test detection of missing front matter."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        # No front matter
        (articles_dir / "no-fm.md").write_text("# Title\n\nContent")

        # With front matter
        (articles_dir / "with-fm.md").write_text("---\ntitle: Test\ntype: article\n---\n# Title")

        issues = check_missing_front_matter(wiki_dir)
        assert any("no-fm" in i.file for i in issues)
        assert not any("with-fm" in i.file for i in issues)


def test_check_empty_articles():
    """Test detection of too-short articles."""
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_dir = Path(tmpdir)
        articles_dir = wiki_dir / "articles"
        articles_dir.mkdir()

        # Empty
        (articles_dir / "short.md").write_text("---\ntitle: Short\n---\n\nVery short.")

        # Long enough
        long_content = "---\ntitle: Long\n---\n\n" + " ".join(["word"] * 100)
        (articles_dir / "long.md").write_text(long_content)

        issues = check_empty_articles(wiki_dir, min_words=50)
        assert any("short" in i.file for i in issues)
        assert not any("long" in i.file for i in issues)
