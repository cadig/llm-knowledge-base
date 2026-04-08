"""CLI entry point for the knowledge base system."""

import click
from rich.console import Console
from pathlib import Path
import subprocess
import sys
from src.config import config

console = Console()


@click.group()
def cli():
    """LLM Knowledge Base — a personal wiki compiled by AI.

    Raw source material (articles, papers, PDFs) is ingested into kb/raw/.
    An LLM compiles that into a structured wiki in kb/wiki/.
    Query the wiki through CLI tools. Answers get filed back, compounding the KB.
    """
    pass


@cli.group()
def ingest():
    """Ingest source material into the knowledge base."""
    pass


@ingest.command()
@click.argument("url")
def clip(url):
    """Ingest a web article by URL."""
    console.print("[yellow]Not implemented yet[/yellow]")


@ingest.command()
@click.argument("path", type=click.Path(exists=True))
def pdf(path):
    """Ingest a PDF file."""
    console.print("[yellow]Not implemented yet[/yellow]")


@ingest.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option(
    "--recursive",
    is_flag=True,
    help="Recursively process subdirectories",
)
def batch(directory, recursive):
    """Ingest all documents from a directory."""
    console.print("[yellow]Not implemented yet[/yellow]")


@ingest.command()
@click.argument("markdown_file", type=click.Path(exists=True))
def images(markdown_file):
    """Download and localize images in a markdown file."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
@click.option(
    "--full",
    is_flag=True,
    help="Full recompilation (default: incremental)",
)
@click.option(
    "--incremental",
    is_flag=True,
    help="Incremental update (default)",
)
def compile(full, incremental):
    """Compile the wiki from raw sources."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
@click.argument("question")
@click.option(
    "--format",
    type=click.Choice(["markdown", "slides", "table"]),
    default="markdown",
    help="Output format",
)
@click.option(
    "--file",
    is_flag=True,
    help="File the answer to kb/outputs/",
)
@click.option(
    "--wiki",
    is_flag=True,
    help="Also add the answer to the wiki (requires --file)",
)
def ask(question, format, file, wiki):
    """Ask a question and get an answer from the wiki."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
@click.argument("query")
@click.option(
    "--json",
    "output_json",
    is_flag=True,
    help="Output as JSON for tool use",
)
def search(query, output_json):
    """Search the wiki by keyword."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
@click.option(
    "--fix",
    is_flag=True,
    help="Automatically fix what can be fixed",
)
def lint(fix):
    """Check the wiki for structural issues."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
def suggest():
    """Get LLM-powered suggestions for improving the wiki."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
def serve():
    """Launch the web UI search interface."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
def view():
    """Open the wiki in a browser (MkDocs viewer)."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
def watch():
    """Watch kb/raw/ and auto-compile on changes."""
    console.print("[yellow]Not implemented yet[/yellow]")


@cli.command()
def setup():
    """Initialize a new knowledge base directory structure."""
    try:
        config.ensure_directories()
        console.print("[green]✓ Knowledge base directory structure created[/green]")
        console.print(f"[dim]Location: {config.KB_ROOT}[/dim]")
        console.print("[dim]Ready to ingest sources with: kb ingest clip <url>[/dim]")
    except Exception as e:
        console.print(f"[red]✗ Setup failed: {e}[/red]", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
