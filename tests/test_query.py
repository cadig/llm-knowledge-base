"""Tests for the Q&A system."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import tempfile
from src.query.ask import select_articles, load_articles, generate_answer


@pytest.fixture
def sample_index():
    """Create a sample wiki index."""
    return """# Knowledge Base Index

- [[arabica-coffee]] — A high-quality coffee species with complex flavors
- [[robusta-coffee]] — A resilient coffee species with bold taste
- [[espresso]] — A concentrated coffee preparation method
"""


@pytest.fixture
def sample_articles():
    """Create sample articles."""
    return {
        "arabica-coffee": """---
title: Arabica Coffee
---

# Arabica Coffee

Arabica is one of two main coffee species. Known for complex flavors with notes of fruit, nuts, and chocolate.

[[robusta-coffee]] — the other main species
[[espresso]] — can be made from arabica beans
""",
        "robusta-coffee": """---
title: Robusta Coffee
---

# Robusta Coffee

Robusta is the second coffee species. Stronger taste with earthy notes, more resistant to disease.

[[arabica-coffee]] — the higher quality species
""",
    }


def test_select_articles_mock(sample_index):
    """Test article selection with mocked LLM."""
    with patch("src.query.ask.get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.complete.return_value = """[[arabica-coffee]]
[[robusta-coffee]]"""

        filenames = select_articles("What are the types of coffee?", sample_index)
        assert "arabica-coffee" in filenames
        assert "robusta-coffee" in filenames


def test_load_articles(sample_articles):
    """Test loading articles from disk."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        articles_dir = tmpdir / "articles"
        articles_dir.mkdir()

        # Write sample articles
        for filename, content in sample_articles.items():
            (articles_dir / f"{filename}.md").write_text(content)

        # Patch config to use temp directory
        with patch("src.query.ask.config") as mock_config:
            mock_config.WIKI_ARTICLES_DIR = articles_dir
            mock_config.WIKI_DIR = tmpdir

            loaded = load_articles(["arabica-coffee", "robusta-coffee"])
            assert "arabica-coffee" in loaded
            assert "robusta-coffee" in loaded
            assert "Arabica" in loaded["arabica-coffee"]


def test_load_articles_missing():
    """Test loading articles when some don't exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        articles_dir = tmpdir / "articles"
        articles_dir.mkdir()

        # Only create one article
        (articles_dir / "test.md").write_text("# Test\n\nContent")

        with patch("src.query.ask.config") as mock_config:
            mock_config.WIKI_ARTICLES_DIR = articles_dir
            mock_config.WIKI_DIR = tmpdir

            loaded = load_articles(["test", "nonexistent"])
            assert "test" in loaded
            assert "nonexistent" not in loaded


def test_generate_answer_mock(sample_articles):
    """Test answer generation with mocked LLM."""
    with patch("src.query.ask.get_client") as mock_get_client:
        with patch("src.query.ask.load_prompt") as mock_load_prompt:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            mock_load_prompt.return_value = "You are a helpful assistant.\n\n{format_instruction}"
            mock_client.complete.return_value = "Arabica and Robusta are the two main coffee species..."

            answer = generate_answer("What are the coffee types?", sample_articles)
            assert "Arabica" in answer
            assert mock_client.complete.called
