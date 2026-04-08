"""Query engine for Q&A against the wiki."""

import re
from pathlib import Path
from datetime import datetime
from rich.console import Console
from src.config import config
from src.llm.client import get_client, LLMError
from src.compile.compiler import load_prompt
from src.ingest.clip import slugify

console = Console()


def load_index() -> str:
    """Load the wiki index for article selection."""
    index_path = config.WIKI_DIR / "_index.md"
    if not index_path.exists():
        return ""

    with open(index_path, "r") as f:
        return f.read()


def select_articles(question: str, index: str) -> list[str]:
    """Use LLM to select relevant articles from the index.

    Returns list of article filenames.
    """
    if not index:
        return []

    client = get_client()

    prompt = f"""Given this knowledge base index, which articles should I read to answer: "{question}"?

{index}

Reply with just the filenames (without paths), one per line, no other text."""

    try:
        response = client.complete(
            "You are helping select relevant articles from a knowledge base.",
            prompt,
            max_tokens=500,
        )

        # Parse filenames from response
        filenames = []
        for line in response.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                # Extract filename from [[slug]] format
                match = re.search(r"\[\[([^\]]+)\]\]", line)
                if match:
                    filenames.append(match.group(1))
                else:
                    # Direct filename
                    filenames.append(line)

        return filenames

    except LLMError as e:
        console.print(f"[yellow]⚠ Failed to select articles: {e}[/yellow]")
        return []


def load_articles(filenames: list[str]) -> dict[str, str]:
    """Load selected articles from the wiki.

    Returns dict of {filename: content}.
    """
    articles = {}

    for filename in filenames:
        # Try multiple path variations
        paths_to_try = [
            config.WIKI_ARTICLES_DIR / f"{filename}.md",
            config.WIKI_DIR / "articles" / f"{filename}.md",
            config.WIKI_DIR / filename if filename.endswith(".md") else config.WIKI_DIR / f"{filename}.md",
        ]

        for path in paths_to_try:
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    articles[filename] = f.read()
                break

    return articles


def generate_answer(
    question: str, articles: dict[str, str], format: str = "markdown"
) -> str:
    """Generate an answer using LLM and selected articles.

    Args:
        question: The user's question
        articles: Dict of {filename: content} to use
        format: Output format (markdown, slides, table)

    Returns:
        The LLM's answer
    """
    if not articles:
        return "No relevant articles found in the knowledge base to answer this question."

    # Format instruction based on output format
    format_instructions = {
        "markdown": "Format your answer as a well-structured markdown document.",
        "slides": "Format your answer as a Marp slide deck (use `---` for slide breaks, `marp: true` in front matter).",
        "table": "Format your answer as a markdown table.",
    }

    format_instruction = format_instructions.get(format, format_instructions["markdown"])

    # Load system prompt
    system_prompt = load_prompt("query").format(format_instruction=format_instruction)

    # Build user message with articles
    user_message = f"# Question\n\n{question}\n\n# Relevant Articles\n\n"
    for filename, content in articles.items():
        user_message += f"\n## {filename}\n\n{content}\n\n"

    client = get_client()
    try:
        answer = client.complete(system_prompt, user_message, max_tokens=4096)
        return answer
    except LLMError as e:
        return f"Error generating answer: {e}"


def ask_question(
    question: str,
    format: str = "markdown",
    file_result: bool = False,
    add_to_wiki: bool = False,
) -> None:
    """Main entry point for asking a question.

    Args:
        question: The question to ask
        format: Output format
        file_result: Whether to save result to kb/outputs/
        add_to_wiki: Whether to add result to wiki (requires file_result)
    """
    # Load index
    index = load_index()
    if not index:
        console.print("[yellow]⚠ No wiki index found. Run kb compile first.[/yellow]")
        return

    # Select articles
    console.print("[blue]Selecting relevant articles...[/blue]")
    filenames = select_articles(question, index)
    if not filenames:
        console.print("[yellow]No relevant articles found[/yellow]")
        return

    console.print(f"[green]Selected {len(filenames)} articles[/green]")

    # Load articles
    articles = load_articles(filenames)
    if not articles:
        console.print("[yellow]No articles could be loaded[/yellow]")
        return

    # Generate answer
    console.print("[blue]Generating answer...[/blue]")
    answer = generate_answer(question, articles, format)

    # Display answer
    console.print("[green]" + "=" * 60 + "[/green]")
    console.print(answer)
    console.print("[green]" + "=" * 60 + "[/green]")

    # File result if requested
    if file_result:
        slug = slugify(question)[:60]
        output_path = config.OUTPUTS_DIR / f"{slug}.md"

        # Create front matter
        from datetime import datetime

        front_matter = f"""---
title: "Answer: {question}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
type: query_result
sources: {filenames}
---

"""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(front_matter + answer)

        console.print(f"[green]✓ Saved to[/green]: {output_path}")

        # Add to wiki if requested
        if add_to_wiki:
            wiki_path = config.WIKI_ARTICLES_DIR / f"{slug}.md"
            with open(wiki_path, "w", encoding="utf-8") as f:
                f.write(front_matter + answer)

            console.print(f"[green]✓ Added to wiki[/green]: {wiki_path}")
            console.print("[dim]Remember to run kb compile to update indexes[/dim]")
