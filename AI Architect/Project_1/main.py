import json
import os

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import httpx
from openai import AsyncOpenAI
from pydantic import BaseModel
import os

app = FastAPI()

# Serve static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def read_root():
    """Serve the main chat interface."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found. Please create static/index.html"}

# Load environment variables from .env
load_dotenv()
api_key = os.getenv("SUPER_MIND_API_KEY")
client = AsyncOpenAI(api_key=api_key, base_url="https://space.ai-builders.com/backend/v1")
SEARCH_API_URL = "https://space.ai-builders.com/backend/v1/search/"


@app.get("/hello/{name}")
async def read_hello(name: str):
    """Return a greeting that includes the provided name."""
    return {"message": f"Hello, World {name}"}


class ChatRequest(BaseModel):
    user_message: str


@app.post("/chat")
async def chat(request: ChatRequest):
    """
    Send a user message to the chat completion API and return the reply.
    Implements an agentic loop that executes tool calls (web_search, read_page) up to 3 turns.
    """
    if not api_key:
        raise HTTPException(status_code=500, detail="API key not configured")

    messages = [{"role": "user", "content": request.user_message}]
    print(f"[User] Initial message: '{request.user_message}'")
    tools = [
        {"type": "function", "function": WEB_SEARCH_FUNCTION_SCHEMA},
        {"type": "function", "function": READ_PAGE_FUNCTION_SCHEMA},
    ]
    tool_fn_map = {
        "web_search": web_search,
        "read_page": read_page,
    }
    max_turns = 3

    for _ in range(max_turns):
        try:
            completion = await client.chat.completions.create(
                model="gpt-5",
                messages=messages,
                tools=tools,
            )
        except Exception as exc:  # Broad catch to surface upstream errors
            raise HTTPException(status_code=502, detail=f"Chat API error: {exc}")

        if not completion.choices:
            raise HTTPException(status_code=502, detail="Empty response from chat API")

        choice = completion.choices[0]
        message = choice.message
        tool_calls = message.tool_calls or []

        # If the model wants to call a tool, execute it and loop.
        if tool_calls:
            try:
                tc_dump = [tc.model_dump() for tc in tool_calls]
                print(f"[Agent] tool_calls: {json.dumps(tc_dump)}")
            except Exception:
                pass

            # Record the assistant tool-call turn
            messages.append(
                {
                    "role": "assistant",
                    "content": message.content,
                    "tool_calls": [tc.model_dump() for tc in tool_calls],
                }
            )

            for tc in tool_calls:
                tool_name = tc.function.name
                tool_label = "search" if tool_name == "web_search" else tool_name
                print(f"[Agent] Decided to call tool: '{tool_label}'")

                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}

                tool_fn = tool_fn_map.get(tool_name)
                if tool_fn is None:
                    result = {"error": f"Unknown tool: {tool_name}"}
                else:
                    # Dispatch to the tool
                    if tool_name == "web_search":
                        query = args.get("query", "")
                        result = await web_search(query)
                    elif tool_name == "read_page":
                        url = args.get("url", "")
                        result = await read_page(url)
                    else:
                        result = {"error": f"Unhandled tool: {tool_name}"}

                print(f"[System] Tool Output: '{result}'")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    }
                )
            # Continue loop to let the model consume tool output.
            continue

        # No tool calls: we have a final answer.
        final_answer = message.content or ""
        print(f"[Agent] Final Answer: '{final_answer}'")
        return {"message": final_answer}

    # Fallback if max turns reached without final answer
    raise HTTPException(
        status_code=504, detail="Max agent turns reached without a final answer"
    )


async def web_search(query: str):
    """Call the internal search API with the provided query string."""
    if not api_key:
        raise HTTPException(status_code=500, detail="API key not configured")

    payload = {"keywords": [query], "max_results": 3}
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        async with httpx.AsyncClient(timeout=15) as session:
            resp = await session.post(SEARCH_API_URL, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Search API returned {exc.response.status_code}",
        )
    except Exception as exc:  # pragma: no cover - defensive catch
        raise HTTPException(status_code=502, detail=f"Search API error: {exc}")


async def read_page(url: str):
    """Fetch a URL and extract main text content (strips scripts/styles/HTML)."""
    if not api_key:
        raise HTTPException(status_code=500, detail="API key not configured")
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": "FastAPI-Agent/1.0"}

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as session:
            resp = await session.get(url, headers=headers)
            resp.raise_for_status()
            text = _extract_text(resp.text)
            # Limit size to avoid bloating context
            return {"url": str(resp.url), "text": text[:4000]}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Read page returned {exc.response.status_code}",
        )
    except Exception as exc:  # pragma: no cover - defensive catch
        raise HTTPException(status_code=502, detail=f"Read page error: {exc}")


def _extract_text(html: str) -> str:
    """Minimal HTML to text extraction."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    # Collapse excessive blank lines
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


# OpenAI function/tool schema describing web_search for function calling
WEB_SEARCH_FUNCTION_SCHEMA = {
    "name": "web_search",
    "description": (
        "Search the web using the internal search API and return up to 3 results."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The natural language search query, e.g. 'Who won the Super Bowl?'.",
            }
        },
        "required": ["query"],
    },
}

READ_PAGE_FUNCTION_SCHEMA = {
    "name": "read_page",
    "description": "Fetch a URL and return the extracted text content (HTML stripped).",
    "parameters": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The absolute URL to fetch and read.",
            }
        },
        "required": ["url"],
    },
}

