"""Configuration management for the knowledge base system."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()


class Config:
    """Configuration for the knowledge base system."""

    def __init__(self):
        """Initialize configuration from environment variables."""
        # Knowledge base paths
        self.KB_ROOT = Path(os.getenv("KB_ROOT", "./kb"))
        self.RAW_DIR = self.KB_ROOT / "raw"
        self.WIKI_DIR = self.KB_ROOT / "wiki"
        self.OUTPUTS_DIR = self.KB_ROOT / "outputs"

        # Raw subdirectories
        self.RAW_ARTICLES_DIR = self.RAW_DIR / "articles"
        self.RAW_PAPERS_DIR = self.RAW_DIR / "papers"
        self.RAW_REPOS_DIR = self.RAW_DIR / "repos"
        self.RAW_IMAGES_DIR = self.RAW_DIR / "images"
        self.RAW_DATASETS_DIR = self.RAW_DIR / "datasets"

        # Wiki subdirectories
        self.WIKI_ARTICLES_DIR = self.WIKI_DIR / "articles"
        self.WIKI_SOURCES_DIR = self.WIKI_DIR / "sources"

        # LLM configuration
        self.LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")
        self.LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")
        self.LLM_API_KEY = os.getenv("LLM_API_KEY")

        # Server configuration
        self.SEARCH_PORT = int(os.getenv("SEARCH_PORT", "8877"))
        self.MKDOCS_PORT = int(os.getenv("MKDOCS_PORT", "8000"))

        # Compilation configuration
        self.MAX_ARTICLES_PER_BATCH = int(os.getenv("MAX_ARTICLES_PER_BATCH", "10"))
        self.CONTEXT_BUDGET_RATIO = float(os.getenv("CONTEXT_BUDGET_RATIO", "0.8"))

    def validate(self):
        """Validate required configuration."""
        if not self.LLM_API_KEY:
            raise ValueError(
                "LLM_API_KEY environment variable is required. "
                "Set it in .env or as an environment variable."
            )

    def ensure_directories(self):
        """Create all necessary directories if they don't exist."""
        dirs = [
            self.RAW_DIR,
            self.RAW_ARTICLES_DIR,
            self.RAW_PAPERS_DIR,
            self.RAW_REPOS_DIR,
            self.RAW_IMAGES_DIR,
            self.RAW_DATASETS_DIR,
            self.WIKI_DIR,
            self.WIKI_ARTICLES_DIR,
            self.WIKI_SOURCES_DIR,
            self.OUTPUTS_DIR,
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)


# Global config instance
config = Config()
