"""LLM-powered semantic linting."""

from pathlib import Path
from rich.console import Console
from src.config import config
from src.llm.client import get_client, LLMError
from src.compile.compiler import load_prompt

console = Console()


def suggest_gaps(wiki_dir: Path = None) -> list[str]:
    """Analyze knowledge base for gaps and suggest improvements."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    index_path = wiki_dir / "_index.md"
    if not index_path.exists():
        return []

    with open(index_path, "r") as f:
        index = f.read()

    # Load gap analysis prompt
    prompt = load_prompt("lint_gaps")

    # Call LLM
    client = get_client()
    try:
        response = client.complete(
            prompt,
            f"Here is the knowledge base index:\n\n{index}",
            max_tokens=2000,
        )

        # Parse response into suggestions
        suggestions = []
        for line in response.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                suggestions.append(line)

        return suggestions

    except LLMError as e:
        console.print(f"[yellow]⚠ Gap analysis failed: {e}[/yellow]")
        return []


def suggest_connections(wiki_dir: Path = None) -> list[str]:
    """Suggest missing connections between articles."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    index_path = wiki_dir / "_index.md"
    if not index_path.exists():
        return []

    with open(index_path, "r") as f:
        index = f.read()

    # Call LLM to find connections
    client = get_client()
    try:
        response = client.complete(
            "You are finding non-obvious connections in a knowledge base.",
            f"""Given this knowledge base index, identify non-obvious connections
between articles that should be linked together:

{index}

Reply with a numbered list of specific suggestions like:
"1. Link article A to article B because..."
""",
            max_tokens=2000,
        )

        # Parse suggestions
        suggestions = []
        for line in response.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                suggestions.append(line)

        return suggestions

    except LLMError as e:
        console.print(f"[yellow]⚠ Connection analysis failed: {e}[/yellow]")
        return []


def check_consistency(wiki_dir: Path = None) -> list[str]:
    """Check for consistency and contradictions between related articles."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    articles_dir = wiki_dir / "articles"
    if not articles_dir.exists():
        return []

    # Get closely related articles (those that link to each other)
    import re

    related_pairs = []
    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r") as f:
            content = f.read()

        links = re.findall(r"\[\[([^\]]+)\]\]", content)
        for link in links:
            # Skip if target doesn't exist
            target_file = articles_dir / f"{link}.md"
            if target_file.exists() and str(article_file) < str(target_file):
                related_pairs.append((article_file.stem, link))

    if not related_pairs:
        return []

    # Check first few pairs for consistency
    client = get_client()
    suggestions = []

    for i, (article1, article2) in enumerate(related_pairs[:3]):
        if i >= 3:  # Limit to avoid too many LLM calls
            break

        file1 = articles_dir / f"{article1}.md"
        file2 = articles_dir / f"{article2}.md"

        with open(file1, "r") as f:
            content1 = f.read()
        with open(file2, "r") as f:
            content2 = f.read()

        prompt = load_prompt("lint_consistency")

        try:
            response = client.complete(
                prompt,
                f"""Article 1 ({article1}):

{content1}

---

Article 2 ({article2}):

{content2}
""",
                max_tokens=500,
            )

            if response and response.strip().lower() not in ["consistent", "no issues"]:
                suggestions.append(f"{article1} ↔ {article2}: {response.strip()}")

        except LLMError:
            continue

    return suggestions
