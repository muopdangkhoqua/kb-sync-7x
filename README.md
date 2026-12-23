# Support-docs assistant

Scrapes help-center articles to Markdown, loads them into a Gemini File Search store through the API, and refreshes the store daily.

## Setup

1. Get an API key at https://aistudio.google.com
2. Copy `.env.sample` to `.env` and set `GEMINI_API_KEY` (`GEMINI_MODEL` is optional).

## Run locally

```bash
pip install -r requirements.txt
python main.py                                   # scrape + upload the delta
python ask.py "How do I add a YouTube video?"    # sanity check
```

With Docker (runs once, exits 0):

```bash
docker build -t docs-job .
docker run -e API_KEY=your_key docs-job
```

## How it works

- `scraper.py` pages through the Zendesk Help Center API, skips drafts and converts each article body to Markdown (`articles/<slug>.md`).
- `uploader.py` stores a SHA-256 hash with every document. On each run: unknown ID is **added**, changed hash is **updated** (new version uploaded, old one deleted), same hash is **skipped**. State lives in the store, so no database is needed. Articles removed from the help center are not yet deleted from the store.
- `ask.py` uses the required system prompt. It falls back to other models on API errors and prints the `Article URL:` lines from the retrieved chunks (added by code, not written by the model).

## Chunking

500 tokens per chunk with 50 tokens of overlap. The article URL is repeated roughly every 1,200 characters so that retrieved chunks carry their source.

Latest full store: 399 files, about 1,740 chunks. The chunk count is an estimate (about 4 characters per token), not a figure reported by the API.

## Daily job

GitHub Actions runs the Docker image once a day (scheduled for 01:17 UTC): [job logs](../../actions/workflows/daily.yml). Each run also keeps `job.log` as an artifact.

## Sample answer
AI Studio's tool list did not include File Search, so the assistant is configured in `ask.py` and the screenshot is taken from the terminal.
![Assistant answering with a cited URL](Screenshot.png)
