"""Structural linting checks."""

import re
from dataclasses import dataclass
from pathlib import Path
from src.config import config
from src.compile.manifest import Manifest


@dataclass
class Issue:
    """A linting issue."""

    check: str  # e.g. "broken_link"
    severity: str  # "error" | "warning"
    file: str  # affected file path
    message: str  # human-readable description
    auto_fixable: bool  # can --fix resolve this?


def check_broken_links(wiki_dir: Path = None) -> list[Issue]:
    """Find [[wikilinks]] pointing to nonexistent articles."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    issues = []
    articles_dir = wiki_dir / "articles"

    if not articles_dir.exists():
        return issues

    # Build set of existing articles
    existing = {f.stem for f in articles_dir.glob("*.md")}

    # Check each article for broken links
    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        links = re.findall(r"\[\[([^\]]+)\]\]", content)
        for link in links:
            if link not in existing:
                issues.append(
                    Issue(
                        check="broken_link",
                        severity="warning",
                        file=str(article_file.relative_to(wiki_dir)),
                        message=f"Broken link: [[{link}]]",
                        auto_fixable=False,
                    )
                )

    return issues


def check_orphan_articles(wiki_dir: Path = None) -> list[Issue]:
    """Find articles with zero inbound [[wikilinks]]."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    issues = []
    articles_dir = wiki_dir / "articles"

    if not articles_dir.exists():
        return issues

    # Count inbound links to each article
    inbound = {f.stem: 0 for f in articles_dir.glob("*.md")}

    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        links = re.findall(r"\[\[([^\]]+)\]\]", content)
        for link in links:
            if link in inbound:
                inbound[link] += 1

    # Find orphans (no inbound links)
    for article_file in articles_dir.glob("*.md"):
        slug = article_file.stem
        if inbound[slug] == 0:
            issues.append(
                Issue(
                    check="orphan_article",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message="No inbound links (orphaned article)",
                    auto_fixable=False,
                )
            )

    return issues


def check_missing_index_entries(wiki_dir: Path = None) -> list[Issue]:
    """Find articles not listed in _index.md."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    issues = []
    articles_dir = wiki_dir / "articles"
    index_path = wiki_dir / "_index.md"

    if not articles_dir.exists() or not index_path.exists():
        return issues

    # Read index
    with open(index_path, "r") as f:
        index_content = f.read()

    # Get articles mentioned in index
    indexed = set(re.findall(r"\[\[([^\]]+)\]\]", index_content))

    # Check for missing entries
    for article_file in articles_dir.glob("*.md"):
        slug = article_file.stem
        if slug not in indexed:
            issues.append(
                Issue(
                    check="missing_index_entry",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message="Not listed in _index.md",
                    auto_fixable=True,
                )
            )

    return issues


def check_missing_front_matter(wiki_dir: Path = None) -> list[Issue]:
    """Find articles missing required front matter fields."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    issues = []
    articles_dir = wiki_dir / "articles"

    if not articles_dir.exists():
        return issues

    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract front matter
        if not content.startswith("---"):
            issues.append(
                Issue(
                    check="missing_front_matter",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message="Missing front matter block",
                    auto_fixable=True,
                )
            )
            continue

        has_title = "title:" in content
        has_type = "type:" in content

        if not has_title:
            issues.append(
                Issue(
                    check="missing_title",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message="Missing 'title' in front matter",
                    auto_fixable=True,
                )
            )

        if not has_type:
            issues.append(
                Issue(
                    check="missing_type",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message="Missing 'type' in front matter",
                    auto_fixable=True,
                )
            )

    return issues


def check_empty_articles(wiki_dir: Path = None, min_words: int = 50) -> list[Issue]:
    """Find articles with no substantive content."""
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    issues = []
    articles_dir = wiki_dir / "articles"

    if not articles_dir.exists():
        return issues

    for article_file in articles_dir.glob("*.md"):
        with open(article_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Count words in body (skip front matter)
        body_start = content.find("\n---\n")
        if body_start > 0:
            body = content[body_start + 5:]
        else:
            body = content

        word_count = len(body.split())

        if word_count < min_words:
            issues.append(
                Issue(
                    check="empty_article",
                    severity="warning",
                    file=str(article_file.relative_to(wiki_dir)),
                    message=f"Too short ({word_count} words, minimum {min_words})",
                    auto_fixable=False,
                )
            )

    return issues


def run_all_checks(
    wiki_dir: Path = None, fix: bool = False
) -> tuple[list[Issue], list[str]]:
    """Run all structural checks.

    Returns: (issues, fixes_applied)
    """
    if wiki_dir is None:
        wiki_dir = config.WIKI_DIR

    all_issues = []
    fixes = []

    # Run checks
    all_issues.extend(check_broken_links(wiki_dir))
    all_issues.extend(check_orphan_articles(wiki_dir))
    all_issues.extend(check_missing_index_entries(wiki_dir))
    all_issues.extend(check_missing_front_matter(wiki_dir))
    all_issues.extend(check_empty_articles(wiki_dir))

    # Auto-fix if requested
    if fix:
        for issue in all_issues:
            if not issue.auto_fixable:
                continue

            if issue.check == "missing_index_entry":
                # Add to _index.md
                index_path = wiki_dir / "_index.md"
                slug = Path(issue.file).stem
                if index_path.exists():
                    with open(index_path, "a") as f:
                        f.write(f"\n- [[{slug}]] — (Added by linter)\n")
                    fixes.append(f"Added {slug} to index")

            elif issue.check == "missing_front_matter":
                # Add basic front matter
                file_path = wiki_dir / issue.file
                with open(file_path, "r") as f:
                    content = f.read()
                if not content.startswith("---"):
                    title = Path(issue.file).stem.replace("-", " ").title()
                    front_matter = f'---\ntitle: {title}\ntype: article\n---\n\n'
                    with open(file_path, "w") as f:
                        f.write(front_matter + content)
                    fixes.append(f"Added front matter to {issue.file}")

    return all_issues, fixes
