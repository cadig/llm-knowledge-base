"""Backlink consistency management."""

import re
from pathlib import Path
from rich.console import Console
from src.config import config

console = Console()


def find_wikilinks(content: str) -> list[str]:
    """Extract all [[wikilink]] references from markdown content."""
    return re.findall(r"\[\[([^\]]+)\]\]", content)


def ensure_backlinks(wiki_dir: Path = None) -> list[str]:
    """Scan all articles for [[wikilinks]]. For every link A→B, ensure B→A exists.

    Returns list of fixes applied.
    """
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    articles_dir = wiki_dir / "articles"
    if not articles_dir.exists():
        return []

    fixes = []

    # Build map of all links
    links = {}  # article -> list of links
    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        article_slug = article_file.stem
        wikilinks = find_wikilinks(content)
        links[article_slug] = wikilinks

    # Ensure bidirectional links
    for article_slug, outbound_links in links.items():
        article_file = articles_dir / f"{article_slug}.md"

        for target_slug in outbound_links:
            target_file = articles_dir / f"{target_slug}.md"

            # Check if target file exists
            if not target_file.exists():
                continue

            # Read target and check for backlink
            with open(target_file, "r", encoding="utf-8") as f:
                target_content = f.read()

            # Check if target has a Related section with backlink
            if f"[[{article_slug}]]" not in target_content:
                # Add backlink to Related section
                if "## Related" not in target_content:
                    target_content += f"\n\n## Related\n\n- [[{article_slug}]]\n"
                else:
                    # Add to existing Related section
                    target_content = target_content.replace(
                        "## Related\n",
                        f"## Related\n\n- [[{article_slug}]]\n",
                    )

                # Write back
                with open(target_file, "w", encoding="utf-8") as f:
                    f.write(target_content)

                fixes.append(f"{target_slug} ← {article_slug}")

    return fixes
