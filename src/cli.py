"""CLI entry point for the knowledge base system."""

import click
from rich.console import Console
from pathlib import Path
import subprocess
import sys
import shutil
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
    from src.ingest.clip import ingest_article_from_url

    ingest_article_from_url(url)


@ingest.command()
@click.argument("path", type=click.Path(exists=True))
def pdf(path):
    """Ingest a PDF file."""
    from src.ingest.pdf import ingest_pdf

    success = ingest_pdf(path)
    if not success:
        sys.exit(1)


@ingest.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option(
    "--recursive",
    is_flag=True,
    help="Recursively process subdirectories",
)
def batch(directory, recursive):
    """Ingest all documents from a directory."""
    from pathlib import Path
    from src.ingest.clip import ingest_article_from_url
    from src.ingest.pdf import ingest_pdf

    directory = Path(directory)
    articles_ingested = 0
    papers_ingested = 0
    files_skipped = 0

    # Determine which files to process
    if recursive:
        files = list(directory.rglob("*"))
    else:
        files = list(directory.glob("*"))

    for filepath in files:
        if not filepath.is_file():
            continue

        suffix = filepath.suffix.lower()

        if suffix == ".md":
            # Copy markdown file
            try:
                dest = config.RAW_ARTICLES_DIR / filepath.name
                shutil.copy2(filepath, dest)
                from src.ingest.metadata import inject_metadata

                inject_metadata(
                    str(dest),
                    title=filepath.stem,
                    source=f"file://{filepath.absolute()}",
                    doc_type="article",
                )
                articles_ingested += 1
            except Exception as e:
                console.print(f"[yellow]⚠ Failed to ingest {filepath}: {e}[/yellow]")
                files_skipped += 1

        elif suffix == ".pdf":
            if ingest_pdf(str(filepath)):
                papers_ingested += 1
            else:
                files_skipped += 1

        elif suffix == ".html":
            # Convert HTML to markdown
            try:
                from markdownify import markdownify as md

                with open(filepath, "r", encoding="utf-8") as f:
                    html = f.read()
                markdown = md(html)

                slug = filepath.stem.replace(" ", "-").lower()[:80]
                dest = config.RAW_ARTICLES_DIR / f"{slug}.md"

                with open(dest, "w", encoding="utf-8") as f:
                    f.write(markdown)

                from src.ingest.metadata import inject_metadata

                inject_metadata(
                    str(dest),
                    title=filepath.stem,
                    source=f"file://{filepath.absolute()}",
                    doc_type="article",
                )
                articles_ingested += 1
            except Exception as e:
                console.print(f"[yellow]⚠ Failed to ingest {filepath}: {e}[/yellow]")
                files_skipped += 1

    console.print(
        f"[green]✓ Ingestion complete[/green]: "
        f"{articles_ingested} articles, {papers_ingested} papers, {files_skipped} skipped"
    )


@ingest.command()
@click.argument("markdown_file", type=click.Path(exists=True))
def images(markdown_file):
    """Download and localize images in a markdown file."""
    from src.ingest.images import download_images

    rewrites = download_images(markdown_file, config.RAW_IMAGES_DIR)
    if rewrites:
        console.print(f"[green]✓ Localized {len(rewrites)} images[/green]")
    else:
        console.print("[dim]No remote images found[/dim]")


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
    from src.compile.compiler import compile_full, compile_incremental
    from src.compile.index import rebuild_index
    from src.compile.backlinks import ensure_backlinks
    from src.search.indexer import WikiIndex

    try:
        if full or not incremental:
            # Default to full if neither specified
            if not (full or incremental):
                full = True

            if full:
                success = compile_full()
            else:
                success = compile_incremental()

            if success:
                # Rebuild indexes and ensure backlinks
                rebuild_index()
                fixes = ensure_backlinks()
                if fixes:
                    console.print(f"[green]✓ Fixed {len(fixes)} backlinks[/green]")

                # Rebuild search index
                index = WikiIndex()
                index.build(config.WIKI_DIR)
                index_path = config.OUTPUTS_DIR / "search.idx"
                index.save(index_path)
                console.print("[green]✓ Rebuilt search index[/green]")

                console.print("[green]✓ Compilation complete[/green]")
            else:
                sys.exit(1)
        else:
            success = compile_incremental()
            if success:
                rebuild_index()
                fixes = ensure_backlinks()
                if fixes:
                    console.print(f"[green]✓ Fixed {len(fixes)} backlinks[/green]")

                # Rebuild search index
                index = WikiIndex()
                index.build(config.WIKI_DIR)
                index_path = config.OUTPUTS_DIR / "search.idx"
                index.save(index_path)
                console.print("[green]✓ Rebuilt search index[/green]")

                console.print("[green]✓ Compilation complete[/green]")
            else:
                sys.exit(1)

    except Exception as e:
        console.print(f"[red]✗ Compilation failed: {e}[/red]", err=True)
        sys.exit(1)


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
    from src.query.ask import ask_question

    try:
        ask_question(question, format=format, file_result=file, add_to_wiki=wiki)
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        sys.exit(1)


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
    from src.search.indexer import WikiIndex
    from src.search.engine import BM25Engine

    try:
        # Build/load index
        index = WikiIndex()
        index_path = config.OUTPUTS_DIR / "search.idx"

        try:
            index.load(index_path)
            if index.is_stale(config.WIKI_DIR):
                console.print("[blue]Rebuilding stale index...[/blue]")
                index.build(config.WIKI_DIR)
                index.save(index_path)
        except:
            index.build(config.WIKI_DIR)
            index.save(index_path)

        # Search
        engine = BM25Engine(index)
        results = engine.search(query, top_k=10)

        if not results:
            console.print("[yellow]No results found[/yellow]")
            return

        if output_json:
            import json
            output = {
                "query": query,
                "count": len(results),
                "results": [
                    {
                        "title": r.title,
                        "filepath": r.filepath,
                        "score": float(r.score),
                        "snippet": r.snippet,
                    }
                    for r in results
                ],
            }
            console.print_json(data=output)
        else:
            # Pretty print
            from rich.table import Table

            table = Table(title=f"Search Results: {query}")
            table.add_column("Title", style="cyan")
            table.add_column("Score", justify="right")
            table.add_column("Path", style="dim")

            for result in results:
                table.add_row(
                    result.title,
                    f"{result.score:.2f}",
                    result.filepath,
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]✗ Search failed: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--fix",
    is_flag=True,
    help="Automatically fix what can be fixed",
)
def lint(fix):
    """Check the wiki for structural issues."""
    from src.lint.structural import run_all_checks
    from rich.table import Table

    try:
        issues, fixes_applied = run_all_checks(fix=fix)

        if not issues:
            console.print("[green]✓ No issues found[/green]")
            return

        # Display issues in a table
        table = Table(title="Wiki Lint Results")
        table.add_column("Severity", style="bold")
        table.add_column("Check", style="cyan")
        table.add_column("File", style="dim")
        table.add_column("Message")

        for issue in sorted(issues, key=lambda x: (x.severity, x.file)):
            style = "red" if issue.severity == "error" else "yellow"
            table.add_row(
                f"[{style}]{issue.severity}[/{style}]",
                issue.check,
                issue.file,
                issue.message,
            )

        console.print(table)

        if fixes_applied:
            console.print(f"\n[green]✓ Applied {len(fixes_applied)} fixes:[/green]")
            for fix_msg in fixes_applied:
                console.print(f"  - {fix_msg}")

    except Exception as e:
        console.print(f"[red]✗ Lint failed: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
def suggest():
    """Get LLM-powered suggestions for improving the wiki."""
    from src.lint.semantic import suggest_gaps, suggest_connections, check_consistency

    try:
        console.print("[blue]Analyzing knowledge base...[/blue]")

        # Get suggestions
        gaps = suggest_gaps()
        connections = suggest_connections()
        consistency = check_consistency()

        all_suggestions = gaps + connections + consistency

        if not all_suggestions:
            console.print("[green]✓ No suggestions at this time[/green]")
            return

        console.print("\n[bold cyan]Knowledge Base Suggestions[/bold cyan]\n")

        if gaps:
            console.print("[bold]Coverage Gaps:[/bold]")
            for i, gap in enumerate(gaps, 1):
                console.print(f"  {i}. {gap}")

        if connections:
            console.print("\n[bold]Suggested Connections:[/bold]")
            for i, conn in enumerate(connections, 1):
                console.print(f"  {i}. {conn}")

        if consistency:
            console.print("\n[bold]Consistency Issues:[/bold]")
            for i, issue in enumerate(consistency, 1):
                console.print(f"  {i}. {issue}")

        console.print(f"\n[green]✓ {len(all_suggestions)} suggestion(s)[/green]")

    except Exception as e:
        console.print(f"[red]✗ Suggestion failed: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--port",
    type=int,
    default=None,
    help=f"Port to run server on (default: {config.SEARCH_PORT})",
)
def serve(port):
    """Launch the web UI search interface."""
    from src.search.server import serve as start_server

    try:
        start_server(port)
    except KeyboardInterrupt:
        console.print("[dim]Server stopped[/dim]")
    except Exception as e:
        console.print(f"[red]✗ Server error: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
def view():
    """Open the wiki in a browser (MkDocs viewer)."""
    try:
        import subprocess
        import webbrowser
        import time

        # Check if mkdocs is installed
        try:
            subprocess.run(["mkdocs", "--version"], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            console.print(
                "[red]✗ MkDocs not installed[/red]",
                err=True,
            )
            console.print("   Install with: pip install llm-kb[docs]")
            sys.exit(1)

        # Start mkdocs server
        console.print(f"[blue]Starting MkDocs server on http://localhost:8000[/blue]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")

        # Open browser after a short delay
        try:
            subprocess.Popen(
                ["mkdocs", "serve", "-f", "mkdocs.yml"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(2)
            webbrowser.open("http://localhost:8000")
        except KeyboardInterrupt:
            console.print("[dim]Server stopped[/dim]")

    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
@click.argument("file_path", type=click.Path(exists=True), required=False)
def present(file_path):
    """Present a slide deck from a markdown file."""
    try:
        import subprocess

        # Check if marp is installed
        try:
            subprocess.run(["marp", "--version"], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            console.print("[red]✗ Marp CLI not installed[/red]", err=True)
            console.print("   Install with: npm install -g @marp-team/marp-cli")
            sys.exit(1)

        if not file_path:
            console.print("[yellow]No file specified. Looking for slides in kb/outputs/[/yellow]")
            # Find markdown files in outputs
            outputs_dir = config.OUTPUTS_DIR
            md_files = list(outputs_dir.glob("*.md"))
            if not md_files:
                console.print("[yellow]No markdown files found in kb/outputs/[/yellow]")
                return
            file_path = str(md_files[0])

        # Run marp
        console.print(f"[blue]Opening {file_path} in Marp...[/blue]")
        subprocess.run(["marp", "--serve", file_path], check=False)

    except KeyboardInterrupt:
        console.print("[dim]Presentation closed[/dim]")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        sys.exit(1)


@cli.command()
def watch():
    """Watch kb/raw/ and auto-compile on changes."""
    try:
        import time
        from pathlib import Path

        try:
            import watchdog
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
        except ImportError:
            console.print("[red]✗ watchdog not installed[/red]", err=True)
            console.print("   Install with: pip install watchdog")
            sys.exit(1)

        class ChangeHandler(FileSystemEventHandler):
            def on_modified(self, event):
                if event.is_directory:
                    return
                if event.src_path.endswith(".md"):
                    console.print(f"[blue]Detected change: {Path(event.src_path).name}[/blue]")
                    from src.compile.compiler import compile_incremental
                    from src.compile.index import rebuild_index
                    from src.compile.backlinks import ensure_backlinks
                    from src.search.indexer import WikiIndex

                    if compile_incremental():
                        rebuild_index()
                        ensure_backlinks()
                        index = WikiIndex()
                        index.build(config.WIKI_DIR)
                        index_path = config.OUTPUTS_DIR / "search.idx"
                        index.save(index_path)
                        console.print("[green]✓ Recompiled[/green]")

        # Start watcher
        observer = Observer()
        handler = ChangeHandler()
        observer.schedule(handler, str(config.RAW_DIR), recursive=True)
        observer.start()

        console.print(f"[blue]Watching {config.RAW_DIR} for changes...[/blue]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
            console.print("[dim]Watcher stopped[/dim]")

        observer.join()

    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]", err=True)
        sys.exit(1)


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
