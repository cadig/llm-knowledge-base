"""Web UI for wiki search."""

from pathlib import Path
import json
import markdown
from src.config import config
from src.search.indexer import WikiIndex
from src.search.engine import BM25Engine

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import HTMLResponse, FileResponse
    from fastapi.staticfiles import StaticFiles
    import uvicorn
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


def create_app():
    """Create FastAPI application."""
    if not HAS_FASTAPI:
        raise ImportError("FastAPI not installed. Install with: pip install llm-kb[search]")

    app = FastAPI(title="LLM Knowledge Base")

    # Load and rebuild index if needed
    index = WikiIndex()
    index_path = config.OUTPUTS_DIR / "search.idx"

    try:
        index.load(index_path)
        if index.is_stale(config.WIKI_DIR):
            index.build(config.WIKI_DIR)
            index.save(index_path)
    except:
        index.build(config.WIKI_DIR)
        index.save(index_path)

    engine = BM25Engine(index)

    @app.get("/", response_class=HTMLResponse)
    def index():
        """Serve the search UI."""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Knowledge Base Search</title>
            <style>
                * { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
                body { max-width: 800px; margin: 2rem auto; padding: 0 1rem; }
                input { width: 100%; padding: 0.5rem; font-size: 1rem; }
                .results { margin-top: 2rem; }
                .result {
                    border: 1px solid #ddd;
                    padding: 1rem;
                    margin-bottom: 1rem;
                    border-radius: 4px;
                }
                .result-title { font-size: 1.2rem; font-weight: bold; color: #0066cc; }
                .result-snippet { color: #666; margin-top: 0.5rem; }
                .result-score { color: #999; font-size: 0.9rem; }
                .no-results { color: #999; }
            </style>
        </head>
        <body>
            <h1>📚 Knowledge Base Search</h1>
            <input type="text" id="search" placeholder="Search articles..." autofocus>
            <div id="results" class="results"></div>

            <script>
                const searchInput = document.getElementById('search');
                const resultsDiv = document.getElementById('results');

                searchInput.addEventListener('input', async (e) => {
                    const query = e.target.value.trim();
                    if (!query) {
                        resultsDiv.innerHTML = '';
                        return;
                    }

                    const response = await fetch(`/search?q=${encodeURIComponent(query)}`);
                    const data = await response.json();

                    if (data.results.length === 0) {
                        resultsDiv.innerHTML = '<p class="no-results">No results found</p>';
                        return;
                    }

                    resultsDiv.innerHTML = data.results.map(r => `
                        <div class="result">
                            <div class="result-title">${r.title}</div>
                            <div class="result-snippet">${r.snippet}</div>
                            <div class="result-score">Score: ${r.score.toFixed(2)}</div>
                        </div>
                    `).join('');
                });
            </script>
        </body>
        </html>
        """

    @app.get("/search")
    def search(q: str):
        """Search endpoint."""
        if not q:
            raise HTTPException(status_code=400, detail="Query required")

        results = engine.search(q, top_k=10)
        return {
            "query": q,
            "results": [
                {
                    "title": r.title,
                    "filepath": r.filepath,
                    "score": r.score,
                    "snippet": r.snippet,
                }
                for r in results
            ],
        }

    return app


def serve(port: int = None):
    """Start the web server."""
    if not HAS_FASTAPI:
        from rich.console import Console
        console = Console()
        console.print("[red]✗ FastAPI not installed[/red]", err=True)
        console.print("   Install with: pip install llm-kb[search]")
        return False

    port = port or config.SEARCH_PORT

    try:
        app = create_app()
        print(f"📚 Starting search server on http://localhost:{port}")
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False
