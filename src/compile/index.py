"""Deterministic index rebuild."""

import re
from pathlib import Path
from rich.console import Console
from src.config import config

console = Console()


def rebuild_index(wiki_dir: Path = None) -> None:
    """Scan all articles, rebuild _index.md from front matter and first paragraphs."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    articles_dir = wiki_dir / "articles"
    if not articles_dir.exists():
        console.print("[yellow]No articles directory found[/yellow]")
        return

    entries = []

    for article_file in sorted(articles_dir.glob("*.md")):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract title from front matter
        title_match = re.search(r'title:\s*["\']?([^"\'\n]+)["\']?', content)
        title = title_match.group(1) if title_match else article_file.stem

        # Extract first non-empty paragraph
        paragraphs = re.split(r"\n\n+", content)
        summary = ""
        for para in paragraphs:
            # Skip front matter and headings
            if para.startswith("---") or para.startswith("#"):
                continue
            # Clean up and use first paragraph
            summary = para.strip()[:100]
            break

        # Create index entry
        slug = article_file.stem
        entries.append(f"- [[{slug}]] — {summary}")

    # Build index file
    index_content = "# Knowledge Base Index\n\n"
    index_content += "All articles in the knowledge base:\n\n"
    index_content += "\n".join(entries)
    index_content += "\n"

    # Write index
    index_path = wiki_dir / "_index.md"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)

    console.print(f"[green]✓ Rebuilt index with {len(entries)} articles[/green]")
