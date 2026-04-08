"""Metadata injection for knowledge base documents."""

import hashlib
from datetime import datetime
from pathlib import Path
import frontmatter


def compute_hash(content: str) -> str:
    """Compute SHA256 hash of content."""
    return "sha256:" + hashlib.sha256(content.encode()).hexdigest()[:16]


def inject_metadata(
    filepath: str,
    title: str,
    source: str,
    doc_type: str,
    tags: list[str] | None = None,
) -> None:
    """Add or update YAML front matter on a markdown file.

    Args:
        filepath: Path to the markdown file
        title: Document title
        source: Original source URL or location
        doc_type: One of: article, paper, repo, dataset
        tags: Optional list of tags
    """
    filepath = Path(filepath)

    # Read the file
    with open(filepath, "r", encoding="utf-8") as f:
        post = frontmatter.load(f)

    # Get the body content
    body = post.content

    # Compute hash from body only
    content_hash = compute_hash(body)

    # Create or update metadata
    post.metadata["title"] = title
    post.metadata["source"] = source
    post.metadata["date_saved"] = datetime.now().strftime("%Y-%m-%d")
    post.metadata["type"] = doc_type
    post.metadata["hash"] = content_hash

    if tags:
        post.metadata["tags"] = tags
    elif "tags" not in post.metadata:
        post.metadata["tags"] = []

    # Write back
    output = frontmatter.dumps(post)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(output)
