"""Tests for the ingestion pipeline."""

import pytest
from pathlib import Path
import tempfile
from src.ingest.metadata import inject_metadata, compute_hash
from src.ingest.clip import slugify, check_duplicate_slug


def test_compute_hash():
    """Test content hashing."""
    content = "Hello, world!"
    h = compute_hash(content)
    assert h.startswith("sha256:")
    assert len(h) == 23  # sha256: + 16 chars


def test_compute_hash_consistency():
    """Test that same content produces same hash."""
    content = "Test content"
    h1 = compute_hash(content)
    h2 = compute_hash(content)
    assert h1 == h2


def test_inject_metadata():
    """Test metadata injection into markdown."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("# Test Article\n\nThis is a test.")
        temp_path = f.name

    try:
        inject_metadata(
            temp_path,
            title="Test Article",
            source="https://example.com",
            doc_type="article",
            tags=["test", "example"],
        )

        # Read back and verify
        with open(temp_path, "r") as f:
            content = f.read()

        assert "title: Test Article" in content or "title: 'Test Article'" in content
        assert "source: https://example.com" in content
        assert "type: article" in content
        assert "date_saved:" in content
        assert "hash: sha256:" in content
        assert "tags:" in content

    finally:
        Path(temp_path).unlink()


def test_slugify():
    """Test slug generation."""
    assert slugify("Hello World") == "hello-world"
    assert slugify("The Quick Brown Fox") == "the-quick-brown-fox"
    assert slugify("UPPERCASE") == "uppercase"
    assert slugify("Multiple   Spaces") == "multiple-spaces"
    assert slugify("With-Dashes-Already") == "with-dashes-already"


def test_slugify_special_chars():
    """Test slug generation removes special characters."""
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("Test@#$%Article") == "testarticle"
    assert slugify("With/Slashes\\Here") == "withslasheshere"


def test_slugify_max_length():
    """Test slug is truncated to max length."""
    long_text = "a" * 100
    slug = slugify(long_text)
    assert len(slug) == 80


def test_check_duplicate_slug():
    """Test duplicate slug detection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # First slug should return unchanged
        assert check_duplicate_slug("test", tmpdir) == "test"

        # Create a file with that slug
        (tmpdir / "test.md").touch()

        # Second call should return suffixed version
        result = check_duplicate_slug("test", tmpdir)
        assert result == "test-1"

        # Create test-1.md
        (tmpdir / "test-1.md").touch()

        # Third call should skip to test-2
        result = check_duplicate_slug("test", tmpdir)
        assert result == "test-2"
