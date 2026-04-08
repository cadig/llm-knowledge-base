"""LLM-powered wiki compiler."""

import re
from pathlib import Path
from typing import Optional
from rich.console import Console
from src.config import config
from src.llm.client import get_client, LLMError
from src.compile.manifest import Manifest, compute_file_hash
from src.ingest.metadata import compute_hash as compute_content_hash

console = Console()


def load_prompt(prompt_name: str) -> str:
    """Load a prompt template from the prompts/ directory."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{prompt_name}.md"
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt not found: {prompt_path}")

    with open(prompt_path, "r") as f:
        return f.read()


def parse_llm_file_output(response: str) -> dict[str, str]:
    """Parse LLM response containing --- FILE: path --- blocks.

    Returns dict of {filepath: content}.
    Validates all paths are within wiki/.
    Logs warnings for malformed blocks.
    """
    files = {}
    pattern = r"--- FILE: ([\w\/\-_\.]+) ---\n(.*?)\n--- END FILE ---"

    matches = re.findall(pattern, response, re.DOTALL)

    for filepath, content in matches:
        # Validate path
        if not filepath.startswith("wiki/"):
            console.print(
                f"[yellow]⚠ Skipping file outside wiki/: {filepath}[/yellow]"
            )
            continue

        # Strip leading/trailing whitespace but preserve internal formatting
        content = content.strip()
        files[filepath] = content

    if not matches:
        # Log raw response for debugging
        debug_path = config.OUTPUTS_DIR / "_debug_last_response.md"
        config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(debug_path, "w") as f:
            f.write(response)
        console.print(
            f"[red]✗ No valid file blocks found in LLM response[/red]",
            err=True,
        )
        console.print(f"[dim]Debug output saved to: {debug_path}[/dim]")

    return files


def collect_raw_files() -> list[tuple[Path, str]]:
    """Collect all markdown files from raw/ directory.

    Returns list of (filepath, content) tuples.
    """
    files = []
    if config.RAW_DIR.exists():
        for filepath in config.RAW_DIR.rglob("*.md"):
            # Skip images
            if "images" in filepath.parts:
                continue

            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            files.append((filepath, content))

    return files


def estimate_tokens(text: str) -> int:
    """Rough estimate of tokens in text (4 chars ≈ 1 token)."""
    return len(text) // 4


def compile_full() -> bool:
    """Perform full wiki compilation from all raw sources.

    Returns True if successful, False otherwise.
    """
    console.print("[blue]Starting full compilation...[/blue]")

    raw_files = collect_raw_files()
    if not raw_files:
        console.print("[yellow]No raw files found[/yellow]")
        return False

    # Build user message with all raw files
    user_message = "# Source Documents\n\n"
    for filepath, content in raw_files:
        rel_path = filepath.relative_to(config.KB_ROOT)
        user_message += f"\n## {rel_path}\n\n{content}\n\n"

    # Estimate tokens
    total_tokens = estimate_tokens(user_message)
    console.print(f"[dim]Estimated input tokens: {total_tokens}[/dim]")

    # Get system prompt
    system_prompt = load_prompt("compile_full")

    # Call LLM
    try:
        client = get_client()
        response = client.complete(system_prompt, user_message, max_tokens=8192)
    except LLMError as e:
        console.print(f"[red]✗ LLM error: {e}[/red]", err=True)
        return False

    # Parse output
    files = parse_llm_file_output(response)
    if not files:
        return False

    # Write files to wiki/
    config.WIKI_DIR.mkdir(parents=True, exist_ok=True)
    written_count = 0
    for filepath, content in files.items():
        full_path = config.KB_ROOT / filepath
        full_path.parent.mkdir(parents=True, exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        written_count += 1
        console.print(f"[green]✓[/green] {filepath}")

    console.print(f"[green]✓ Wrote {written_count} files[/green]")

    # Update manifest
    manifest = Manifest()
    for filepath, content in raw_files:
        rel_path = str(filepath.relative_to(config.KB_ROOT))
        content_hash = compute_content_hash(content)
        # For now, assume all raw files contribute to all articles
        manifest.mark_compiled(rel_path, content_hash, [])

    manifest.set_last_full_compile()
    manifest.save()

    console.print("[green]✓ Manifest updated[/green]")

    return True


def compile_incremental() -> bool:
    """Perform incremental compilation of changed sources.

    Returns True if successful, False otherwise.
    """
    manifest = Manifest()
    changed = manifest.get_changed_files()

    if not changed:
        console.print("[dim]Nothing to compile[/dim]")
        return True

    console.print(f"[blue]Compiling {len(changed)} changed files...[/blue]")

    # Load changed files
    changed_content = []
    for rel_path in changed:
        full_path = config.KB_ROOT / rel_path
        if full_path.exists():
            with open(full_path, "r", encoding="utf-8") as f:
                changed_content.append((rel_path, f.read()))

    if not changed_content:
        return True

    # Load current index for context
    index_path = config.WIKI_DIR / "_index.md"
    index_context = ""
    if index_path.exists():
        with open(index_path, "r") as f:
            index_context = f.read()

    # Build user message
    user_message = f"# Current Index\n\n{index_context}\n\n# Changed Source Files\n\n"
    for rel_path, content in changed_content:
        user_message += f"\n## {rel_path}\n\n{content}\n\n"

    system_prompt = load_prompt("compile_incremental")

    # Call LLM
    try:
        client = get_client()
        response = client.complete(system_prompt, user_message, max_tokens=8192)
    except LLMError as e:
        console.print(f"[red]✗ LLM error: {e}[/red]", err=True)
        return False

    # Parse and write output
    files = parse_llm_file_output(response)
    if not files:
        return False

    written_count = 0
    for filepath, content in files.items():
        full_path = config.KB_ROOT / filepath
        full_path.parent.mkdir(parents=True, exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        written_count += 1
        console.print(f"[green]✓[/green] {filepath}")

    console.print(f"[green]✓ Wrote {written_count} files[/green]")

    # Update manifest
    for rel_path, content in changed_content:
        content_hash = compute_content_hash(content)
        manifest.mark_compiled(rel_path, content_hash, [])

    manifest.save()

    return True
