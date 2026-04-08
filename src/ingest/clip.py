"""Web article clipping and ingestion."""

import re
from pathlib import Path
from typing import Optional
import httpx
from readability import Document
from markdownify import markdownify as md
from rich.console import Console

from src.config import config
from src.ingest.metadata import inject_metadata
from src.ingest.images import download_images

console = Console()


def slugify(text: str, max_length: int = 80) -> str:
    """Convert text to a slug suitable for filenames."""
    # Convert to lowercase
    slug = text.lower().strip()
    # Replace spaces with hyphens
    slug = re.sub(r"\s+", "-", slug)
    # Keep only alphanumeric, hyphens, underscores
    slug = re.sub(r"[^a-z0-9\-_]", "", slug)
    # Replace multiple hyphens with single
    slug = re.sub(r"-+", "-", slug)
    # Remove leading/trailing hyphens
    slug = slug.strip("-")
    # Limit length
    return slug[:max_length]


def check_duplicate_slug(slug: str, articles_dir: Path) -> Optional[str]:
    """Check if slug exists, return modified slug if needed."""
    base_slug = slug
    target_file = articles_dir / f"{slug}.md"

    if not target_file.exists():
        return slug

    # Append numeric suffix
    counter = 1
    while True:
        new_slug = f"{base_slug}-{counter}"
        target_file = articles_dir / f"{new_slug}.md"
        if not target_file.exists():
            return new_slug
        counter += 1


def ingest_article_from_url(url: str, timeout: int = 30) -> Optional[Path]:
    """Fetch and convert a web article to markdown.

    Args:
        url: URL of the article
        timeout: HTTP timeout in seconds

    Returns:
        Path to the created markdown file, or None if failed
    """
    try:
        # Fetch the URL
        response = httpx.get(url, timeout=timeout, follow_redirects=True)
        response.raise_for_status()

        # Extract article content
        doc = Document(response.text)
        title = doc.short_title() or "Untitled"
        html_content = doc.summary()

        # Convert to markdown
        markdown_content = md(html_content)

        # Generate slug and check for duplicates
        slug = slugify(title)
        final_slug = check_duplicate_slug(slug, config.RAW_ARTICLES_DIR)

        if final_slug != slug:
            console.print(f"[yellow]⚠ Slug collision, using: {final_slug}[/yellow]")

        # Write markdown file
        filepath = config.RAW_ARTICLES_DIR / f"{final_slug}.md"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        # Inject metadata
        inject_metadata(
            str(filepath),
            title=title,
            source=url,
            doc_type="article",
        )

        # Download images
        download_images(str(filepath), config.RAW_IMAGES_DIR)

        console.print(f"[green]✓ Ingested article[/green]: {filepath}")
        return filepath

    except httpx.TimeoutException:
        console.print(f"[red]✗ Timeout fetching {url}[/red]", err=True)
        return None
    except httpx.HTTPStatusError as e:
        console.print(f"[red]✗ HTTP error {e.response.status_code}: {url}[/red]", err=True)
        return None
    except Exception as e:
        console.print(f"[red]✗ Failed to ingest {url}: {e}[/red]", err=True)
        return None
