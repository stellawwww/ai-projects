# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Structure

Two independent FastAPI projects, each with its own `.venv` and `.env`:

- `Project 1/` — Agentic web search chatbot
- `Project 2 - TM post engine/` — Toastmasters social media post generator

## Running the Apps

Each project runs the same way. From inside the project directory:

```bash
# Start the server (hot-reload)
uv run uvicorn main:app --reload

# Or run directly
uv run python main.py
```

Both apps serve on `http://127.0.0.1:8000` with the web UI at `/`.

## Environment Setup

Each project needs a `.env` file. Copy from the example and fill in `SUPER_MIND_API_KEY`:

```bash
cp .env.example .env
```

The LLM API is OpenAI-compatible, hosted at `https://space.ai-builders.com/backend/v1`, using model `gpt-5`. All LLM calls go through the `AsyncOpenAI` client with a custom `base_url`.

## Architecture

### Project 1 — Agentic Chatbot

`main.py` is the entire app. The `/chat` endpoint runs an **agentic loop** (up to 3 turns):
1. User message → LLM with two tool schemas (`web_search`, `read_page`)
2. If the LLM returns tool calls, execute them and feed results back
3. Repeat until the LLM returns a plain text answer or max turns reached

`web_search` calls the internal search API (`/search/` endpoint on the same base URL). `read_page` fetches a URL via httpx and strips HTML with BeautifulSoup.

### Project 2 — TM Post Engine

The main FastAPI app (`main.py`) delegates to four service modules:

- **`services/text_parser.py`** — LLM call that accepts raw text (pasted meeting schedule) and returns structured JSON with date, Zoom link, meeting ID, passcode. Strips markdown code fences before JSON parsing.

- **`services/post_generator.py`** — LLM call that generates the post copy. Contains all hardcoded club constants (`CLUB_NAME`, `MEETING_TIME`, location, hashtags, etc.) — edit here to customize for a different club. Optionally does one web search turn (`use_search=True`) to look up best practices.

- **`services/schedule_calculator.py`** — Pure date math. Meetings are always 2nd and 4th Tuesdays. Posting dates are 10:00 AM ET, 7 days and 1 day before each meeting. All timezone work uses `pytz`.

- **`services/api_integration.py`** — Optional Facebook Graph API (`v18.0`) and LinkedIn API integration. Facebook scheduling requires posts to be 10 min–30 days in the future. If credentials are missing, `post_to_facebook()` returns a fallback-to-manual result without raising.

**User flow for Project 2:**
1. `POST /api/parse-and-generate` — parse raw text, generate all posts (held for approval)
2. `POST /api/approve-and-post-facebook` — publish one approved post to Facebook

## Installing Dependencies

```bash
cd "Project 1"      # or "Project 2 - TM post engine"
uv pip install -r requirements.txt
```

## Facebook API

Credentials needed in `.env`: `FACEBOOK_PAGE_ACCESS_TOKEN` and `FACEBOOK_PAGE_ID`. Setup details are in `Project 2 - TM post engine/FACEBOOK_SETUP.md`. The Page Access Token doesn't expire (unless revoked), unlike short-lived user tokens.
