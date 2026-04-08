"""Image downloading and localization."""

import hashlib
import re
from pathlib import Path
from typing import Optional
import httpx
from rich.console import Console

console = Console()


def get_image_extension(url: str) -> str:
    """Extract file extension from URL."""
    # Remove query params
    path = url.split("?")[0]
    if "." in path:
        return path.split(".")[-1].lower()
    return "jpg"  # default


def generate_image_filename(url: str) -> str:
    """Generate deterministic filename from URL."""
    url_hash = hashlib.sha256(url.encode()).hexdigest()[:8]
    ext = get_image_extension(url)
    return f"{url_hash}.{ext}"


def download_images(markdown_filepath: str, images_dir: Path, timeout: int = 30) -> list[tuple[str, str]]:
    """Download and localize images in a markdown file.

    Args:
        markdown_filepath: Path to the markdown file
        images_dir: Directory to save images to
        timeout: HTTP timeout in seconds

    Returns:
        List of (old_url, new_local_path) tuples for rewriting
    """
    images_dir.mkdir(parents=True, exist_ok=True)
    filepath = Path(markdown_filepath)

    if not filepath.exists():
        console.print(f"[red]✗ File not found: {filepath}[/red]")
        return []

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Find all image references: ![alt](url)
    image_pattern = r"!\[([^\]]*)\]\(([^\)]+)\)"
    images = re.findall(image_pattern, content)

    rewrites = []
    for alt_text, img_url in images:
        # Skip local paths
        if img_url.startswith(("./", "../", "/")):
            continue

        # Skip http/https that are already local
        if not img_url.startswith(("http://", "https://")):
            continue

        filename = generate_image_filename(img_url)
        local_path = images_dir / filename

        # Skip if already downloaded
        if local_path.exists():
            rewrites.append((img_url, f"../images/{filename}"))
            continue

        # Download
        try:
            response = httpx.get(img_url, timeout=timeout)
            response.raise_for_status()
            with open(local_path, "wb") as f:
                f.write(response.content)
            console.print(f"[green]✓[/green] Downloaded image: {img_url}")
            rewrites.append((img_url, f"../images/{filename}"))
        except Exception as e:
            console.print(f"[yellow]⚠ Failed to download {img_url}: {e}[/yellow]")

    # Rewrite markdown file with local image references
    if rewrites:
        for old_url, new_path in rewrites:
            content = content.replace(f"({old_url})", f"({new_path})")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    return rewrites
