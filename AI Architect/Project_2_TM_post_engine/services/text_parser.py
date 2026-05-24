"""Natural language parser for extracting meeting information from unstructured text."""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
api_key = os.getenv("SUPER_MIND_API_KEY")
client = AsyncOpenAI(api_key=api_key, base_url="https://space.ai-builders.com/backend/v1")


async def parse_meeting_info(text: str) -> List[Dict]:
    """
    Parse unstructured text to extract meeting information.
    
    Args:
        text: Unstructured text containing meeting information
    
    Returns:
        List of meeting dictionaries, each containing:
        - date: datetime object
        - zoom_link: str
        - zoom_meeting_id: Optional[str]
        - zoom_passcode: Optional[str]
    
    Example input:
        "January 13, 2026
        
        https://tinyurl.com/yc5neaz6
        
        Meeting ID: 886 1832 8340
        Passcode: 541813"
    """
    if not api_key:
        raise ValueError("API key not configured")

    prompt = f"""You are a meeting information parser. Extract meeting details from the following text.

Text to parse:
{text}

Extract all meetings from this text. Each meeting should have:
- date: The meeting date (parse to ISO format YYYY-MM-DD)
- zoom_link: The Zoom meeting link (URL or tinyurl)
- zoom_meeting_id: The meeting ID if provided (may be formatted with spaces like "886 1832 8340")
- zoom_passcode: The passcode if provided

If multiple meetings are present (indicated by multiple dates), extract each one separately.

Return ONLY a valid JSON array of meeting objects. Each object should have these exact keys:
- "date": string in YYYY-MM-DD format
- "zoom_link": string
- "zoom_meeting_id": string or null
- "zoom_passcode": string or null

Example output format:
[
  {{
    "date": "2026-01-13",
    "zoom_link": "https://tinyurl.com/yc5neaz6",
    "zoom_meeting_id": "886 1832 8340",
    "zoom_passcode": "541813"
  }},
  {{
    "date": "2026-01-27",
    "zoom_link": "https://tinyurl.com/msccfd75",
    "zoom_meeting_id": "810 8890 5571",
    "zoom_passcode": "933565"
  }}
]

Return ONLY the JSON array, no other text."""

    try:
        completion = await client.chat.completions.create(
            model="gpt-5",
            messages=[{"role": "user", "content": prompt}],
        )

        if not completion.choices:
            raise ValueError("Empty response from LLM API")

        response_text = completion.choices[0].message.content.strip()
        
        # Clean up response - remove markdown code blocks if present
        if response_text.startswith("```"):
            # Remove markdown code blocks
            lines = response_text.split("\n")
            start_idx = 0
            end_idx = len(lines)
            for i, line in enumerate(lines):
                if line.strip().startswith("```"):
                    if start_idx == 0:
                        start_idx = i + 1
                    else:
                        end_idx = i
                        break
            response_text = "\n".join(lines[start_idx:end_idx])
        
        # Parse JSON
        meetings = json.loads(response_text)
        
        # Validate and convert dates
        parsed_meetings = []
        for meeting in meetings:
            try:
                date_str = meeting.get("date", "")
                meeting_date = datetime.strptime(date_str, "%Y-%m-%d")
                
                parsed_meetings.append({
                    "date": meeting_date,
                    "zoom_link": meeting.get("zoom_link", ""),
                    "zoom_meeting_id": meeting.get("zoom_meeting_id") or None,
                    "zoom_passcode": meeting.get("zoom_passcode") or None
                })
            except (ValueError, KeyError) as e:
                print(f"Error parsing meeting: {e}")
                continue
        
        return parsed_meetings

    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse LLM response as JSON: {e}")
    except Exception as e:
        raise ValueError(f"Error parsing meeting information: {e}")


