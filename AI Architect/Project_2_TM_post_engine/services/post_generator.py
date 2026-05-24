"""LLM-powered post generator for Toastmasters social media posts."""
import json
import os
from datetime import datetime
from typing import Optional
import httpx
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
api_key = os.getenv("SUPER_MIND_API_KEY")
client = AsyncOpenAI(api_key=api_key, base_url="https://space.ai-builders.com/backend/v1")
SEARCH_API_URL = "https://space.ai-builders.com/backend/v1/search/"

# Club constants
CLUB_NAME = "Cosmopolitan Toastmasters"
DISTRICT = "District 83"
MEETING_TIME = "12:00 PM – 1:00 PM (ET)"
IN_PERSON_LOCATION = "600 Mountain Ave, Murray Hill, NJ"
EMAIL = "speakers2leaders@gmail.com"
WEBSITE = "cosmopolitan.toastmastersclubs.org"
HASHTAGS = "#toastmasters #publicspeaking #leadership #district83 #toastmastersclub #hybridmeetings"


async def web_search(query: str):
    """Call the internal search API with the provided query string."""
    if not api_key:
        return {"error": "API key not configured"}

    payload = {"keywords": [query], "max_results": 3}
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        async with httpx.AsyncClient(timeout=15) as session:
            resp = await session.post(SEARCH_API_URL, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:
        return {"error": f"Search API error: {exc}"}


# OpenAI function/tool schema for web_search
WEB_SEARCH_FUNCTION_SCHEMA = {
    "name": "web_search",
    "description": (
        "Search the web using the internal search API to find Toastmasters best practices, "
        "example social media posts, or engagement tips for public speaking clubs."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query, e.g. 'Toastmasters social media post examples' or 'public speaking club engagement tips'.",
            }
        },
        "required": ["query"],
    },
}


def format_date_for_post(date: datetime) -> str:
    """Format datetime for post display."""
    return date.strftime("%A, %B %d, %Y")


def extract_zoom_info(zoom_link: str) -> dict:
    """
    Extract Zoom meeting ID and passcode from Zoom link.
    Zoom links typically look like: https://zoom.us/j/85146795591?pwd=xxxxx
    or tinyurl.com/4z7u4ac2 which redirects to a Zoom link.
    """
    zoom_info = {
        "meeting_id": "",
        "passcode": ""
    }
    
    # If it's a tinyurl or short link, we can't extract directly
    # User will need to provide meeting ID and passcode separately if needed
    # For now, we'll use the link as-is
    
    return zoom_info


async def generate_post_with_llm(
    meeting_date: datetime,
    zoom_link: str,
    platform: str,
    post_type: str,
    zoom_meeting_id: Optional[str] = None,
    zoom_passcode: Optional[str] = None,
    use_search: bool = False
) -> str:
    """
    Generate a social media post using LLM.
    
    Args:
        meeting_date: The meeting date
        zoom_link: Zoom meeting link
        platform: "facebook" or "linkedin"
        post_type: "one_week_before" or "one_day_before"
        zoom_meeting_id: Optional Zoom meeting ID
        zoom_passcode: Optional Zoom passcode
        use_search: Whether to use search tool for best practices (one iteration)
    
    Returns:
        Formatted post content
    """
    if not api_key:
        raise ValueError("API key not configured")

    # Format meeting date
    formatted_date = format_date_for_post(meeting_date)
    
    # Determine urgency/timing message
    if post_type == "one_day_before":
        timing_message = "Happening Tomorrow!"
    else:
        timing_message = f"Happening Next Week!"

    # Build the prompt
    prompt = f"""You are creating a social media post for {CLUB_NAME} - {DISTRICT}.

Meeting Information:
- Date: {formatted_date}
- Time: {MEETING_TIME}
- In-Person Location: {IN_PERSON_LOCATION}
- Zoom Link: {zoom_link}
"""
    
    if zoom_meeting_id:
        prompt += f"- Meeting ID: {zoom_meeting_id}\n"
    if zoom_passcode:
        prompt += f"- Passcode: {zoom_passcode}\n"
    
    prompt += f"""
- Contact Email: {EMAIL}
- Website: {WEBSITE}

Post Requirements:
- Platform: {"Both Facebook and LinkedIn (create content suitable for both platforms)" if platform == "both" else platform.capitalize()}
- Post Type: {post_type.replace('_', ' ').title()} ({"1 day before" if post_type == "one_day_before" else "1 week before"} the meeting)
- Opening: Start with an engaging sentence, then mention "{timing_message}"
- Include all meeting details (date, time, location, Zoom info)
- Mention that guests are welcome
- Include contact information
- Use appropriate emojis (📅 for date, 📱 for time, 📍 for location, 💵 for Zoom, 👥 for contact)
- Include hashtags: {HASHTAGS}

Example Format (works for both Facebook and LinkedIn):
---
Happening Tomorrow!
Looking to boost your confidence, sharpen your communication skills, or just connect with a welcoming group of people?
Join us for our next Cosmopolitan Toastmasters Club – District 83 hybrid meeting!
📅 Tuesday, August 26, 2025
📱 12:00 PM – 1:00 PM (ET)
📍 In Person: 600 Mountain Ave, Murray Hill, NJ
💵 Zoom link: tinyurl.com/4z7u4ac2
🎯 Meeting ID: 851 4679 5591
📍 Passcode: 644178
👥 Questions? Email: speakers2leaders@gmail.com
🌐 Website: cosmopolitan.toastmastersclubs.org
#toastmasters #publicspeaking #leadership #district83
#toastmastersclub #hybridmeetings
---

Generate a similar post following this format, adapting it for:
- The specific meeting date provided
- {"Both Facebook and LinkedIn platforms (use a professional, engaging tone that works well on both)" if platform == "both" else f"The {platform} platform (slightly adjust tone/style if needed)"}
- The {post_type} timing context

Make it engaging, professional, and welcoming. Include all the meeting details clearly."""

    messages = [{"role": "user", "content": prompt}]
    tools = [{"type": "function", "function": WEB_SEARCH_FUNCTION_SCHEMA}]
    tool_fn_map = {"web_search": web_search}
    max_turns = 2 if use_search else 1

    for turn in range(max_turns):
        try:
            completion = await client.chat.completions.create(
                model="gpt-5",
                messages=messages,
                tools=tools if turn == 0 and use_search else None,
            )
        except Exception as exc:
            raise ValueError(f"LLM API error: {exc}")

        if not completion.choices:
            raise ValueError("Empty response from LLM API")

        choice = completion.choices[0]
        message = choice.message
        tool_calls = message.tool_calls or []

        # If the model wants to call a tool, execute it and loop (only on first turn if use_search)
        if tool_calls and turn == 0 and use_search:
            messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [tc.model_dump() for tc in tool_calls],
            })

            for tc in tool_calls:
                tool_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}

                tool_fn = tool_fn_map.get(tool_name)
                if tool_fn:
                    if tool_name == "web_search":
                        query = args.get("query", "")
                        result = await web_search(query)
                    else:
                        result = {"error": f"Unhandled tool: {tool_name}"}

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    })
            continue

        # No tool calls: we have a final answer
        final_answer = message.content or ""
        return final_answer.strip()

    # Fallback if max turns reached
    raise ValueError("Max iterations reached without final answer")

