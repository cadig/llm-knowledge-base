# LLM Knowledge Base

A local, LLM-maintained personal knowledge base system. Raw source material is ingested into a `raw/` directory and compiled into a structured markdown wiki with articles, indexes, and backlinks. Query the wiki through CLI tools. Answers get filed back into the wiki, compounding the knowledge base over time.

## Quick Start

```bash
# Install
pip install -e .

# Setup a new knowledge base
kb setup

# Ingest content
kb ingest clip https://example.com/article
kb ingest pdf paper.pdf
kb ingest batch ./downloads/

# Compile the wiki
kb compile

# Ask questions
kb ask "What are the key ideas in my knowledge base?"

# Search
kb search "attention mechanisms"

# View
kb view  # Open in browser
```

## Architecture

- **Phase 1:** Project skeleton, configuration, and CLI
- **Phase 2:** Ingestion pipeline (web clipping, PDFs, images)
- **Phase 3:** Wiki compilation engine with LLM
- **Phase 4:** Q&A system against the wiki
- **Phase 5:** Full-text search (BM25) and web UI
- **Phase 6:** Linting and health checks
- **Phase 7:** MkDocs viewer and slide rendering

The `main` branch contains source code only. Knowledge data lives in `kb/` and is gitignored.

## Configuration

Set these environment variables (or create a `.env` file):

```
LLM_PROVIDER=anthropic           # or openai, etc.
LLM_MODEL=claude-sonnet-4-20250514
LLM_API_KEY=sk-...               # Required
KB_ROOT=./kb                     # Path to knowledge base directory
```

## License

MIT
