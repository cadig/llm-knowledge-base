"""PDF ingestion and conversion."""

import shutil
from pathlib import Path
from rich.console import Console

from src.config import config
from src.ingest.metadata import inject_metadata
from src.ingest.clip import slugify

console = Console()


def ingest_pdf(pdf_path: str) -> bool:
    """Ingest a PDF file.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        True if successful, False otherwise
    """
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        console.print(f"[red]✗ PDF not found: {pdf_path}[/red]", err=True)
        return False

    # Check if pymupdf4llm is installed
    try:
        import pymupdf4llm
    except ImportError:
        console.print(
            "[red]✗ pymupdf4llm not installed[/red]",
            err=True,
        )
        console.print("   Install with: pip install llm-kb[pdf]")
        return False

    try:
        # Copy original PDF to raw/papers/
        original_pdf_path = config.RAW_PAPERS_DIR / pdf_path.name
        shutil.copy2(pdf_path, original_pdf_path)

        # Convert to markdown
        markdown_content = pymupdf4llm.to_markdown(str(pdf_path))

        # Generate slug from filename
        stem = pdf_path.stem
        slug = slugify(stem)

        # Write markdown
        markdown_path = config.RAW_PAPERS_DIR / f"{slug}.md"
        with open(markdown_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        # Inject metadata
        inject_metadata(
            str(markdown_path),
            title=stem,
            source=f"file://{original_pdf_path.absolute()}",
            doc_type="paper",
        )

        console.print(f"[green]✓ Ingested PDF[/green]: {markdown_path}")
        return True

    except Exception as e:
        console.print(f"[red]✗ Failed to ingest PDF: {e}[/red]", err=True)
        return False
