---
name: Toastmasters PR Post Generator
overview: Build a web application using FastAPI with a modern web UI that generates formatted Facebook/LinkedIn posts for Toastmasters meetings. The tool will accept meeting dates and Zoom links, automatically calculate posting schedules (one week before and one day before each meeting), and provide both API integration options and copy-paste formats.
todos:
  - id: setup_project
    content: Set up FastAPI project structure with dependencies matching Project 1 (fastapi, uvicorn, openai, httpx, python-dotenv, python-dateutil)
    status: completed
  - id: create_main_app
    content: Create main.py with FastAPI app setup, static file serving, and AsyncOpenAI client initialization (same pattern as Project 1)
    status: completed
  - id: implement_schedule_calculator
    content: Implement schedule_calculator.py to find 2nd/4th Tuesdays and calculate posting dates (one week before and one day before)
    status: completed
  - id: implement_post_generator
    content: Implement post_generator.py with LLM-powered generation using AsyncOpenAI (single call with prompt, optionally use search tool for one iteration)
    status: completed
  - id: create_api_endpoints
    content: Create FastAPI endpoints in main.py for generating posts (/api/generate-post, /api/generate-month-posts)
    status: completed
  - id: build_web_ui
    content: Build web UI (single HTML file like Project 1) with form inputs, post preview, and copy-to-clipboard functionality
    status: completed
  - id: add_api_integration
    content: Create api_integration.py module with LinkedIn/Facebook API handlers (with fallback support)
    status: completed
  - id: create_documentation
    content: Create README.md with setup instructions, API integration guide, and usage examples
    status: completed
  - id: add_env_template
    content: Create .env.example with SUPER_MIND_API_KEY placeholder and optional LinkedIn/Facebook API credentials
    status: completed
  - id: implement_text_parser
    content: Create services/text_parser.py to parse unstructured meeting information text using LLM
    status: completed
  - id: update_ui_single_input
    content: Update static/index.html to have single text area input instead of multiple form fields
    status: completed
  - id: update_api_endpoints
    content: Update main.py API endpoints to accept text input and parse meetings, generate for both platforms
    status: completed
  - id: implement_auto_facebook_posting
    content: Implement automatic Facebook posting in the generate flow, show posting status
    status: completed
  - id: update_post_display
    content: Update UI to show Facebook posts (with status) and LinkedIn posts (with copy buttons) separately
    status: completed
---

# Toastmasters PR Post Generator

## Overview

A web application that automates the creation of social media posts for Toastmasters club meetings. Users paste meeting information in natural text format, and the tool automatically parses the information, generates formatted posts for both Facebook and LinkedIn, and automatically posts to Facebook via API while providing LinkedIn posts for copy-paste.

## Architecture

```mermaid
flowchart TD
    A[User Pastes Text] --> B[Web UI]
    B --> C[FastAPI Backend]
    C --> D[Text Parser Service]
    D --> E[LLM Parse Meeting Info]
    E --> F[Extract Meetings]
    F --> G[For Each Meeting]
    G --> H[Schedule Calculator]
    H --> I[Calculate Posting Dates]
    G --> J[Post Generator]
    J --> K[Generate Facebook Post]
    J --> L[Generate LinkedIn Post]
    K --> M[Auto-Post to Facebook API]
    L --> N[Copy-Paste Ready]
    M --> O[Display with Status]
    N --> O
    I --> O
```



## Project Structure

Following the Project 1 FastAPI setup pattern:

```javascript
project/
├── main.py                     # FastAPI application entry point (similar to Project 1)
├── services/
│   ├── __init__.py
│   ├── post_generator.py       # LLM-powered post generation service
│   ├── schedule_calculator.py  # Calculate posting dates (2nd/4th Tuesdays)
│   └── api_integration.py      # LinkedIn/Facebook API handlers (optional)
├── static/
│   └── index.html              # Web UI (single file like Project 1)
├── requirements.txt
├── README.md
└── .env.example                # Environment variables (SUPER_MIND_API_KEY)
```



## Key Features

### 1. Natural Language Input Parsing

- Single text box for pasting meeting information in any format
- Automatically parse and extract:
- Meeting dates (e.g., "January 13, 2026")
- Zoom links (e.g., "https://tinyurl.com/yc5neaz6")
- Meeting IDs (e.g., "886 1832 8340")
- Passcodes (e.g., "541813")
- Support multiple meetings in one paste (detects multiple date blocks)
- Uses LLM for intelligent parsing of unstructured text

### 2. Post Generation

- Generate posts for ALL meetings found in the input
- Always generate for BOTH Facebook and LinkedIn (no platform selection needed)
- Generate 2 posts per meeting:
- Post 1: One week before meeting
- Post 2: One day before meeting
- Example: 2 meetings = 4 total posts (2 Facebook + 2 LinkedIn for each meeting)

### 3. Automatic Facebook Posting

- Automatically post to Facebook via Graph API
- Schedule posts at correct times (10 AM ET, one week before and one day before)
- Show posting status and confirmation
- Fallback to copy-paste if API fails

### 4. LinkedIn Copy-Paste Format

- Generate LinkedIn posts in easy-to-copy format
- Display all LinkedIn posts with copy buttons
- User manually schedules on LinkedIn (API setup is complex)

### 5. Web Interface

- Single text area: "What's your meeting information?"
- Clean, simple UI focused on the text input
- Prominent posting schedule display: Large, highlighted box showing "Schedule This Post For [Date] at 10:00 AM ET"
- Display generated posts with:
- Facebook posts section (blue theme): Auto-posted with status indicators (✅ Posted / ⚠️ Not posted)
- LinkedIn posts section (green theme): Copy-paste ready with copy buttons
- Each post card shows prominent posting schedule at the top
- Meeting date context displayed below posting schedule

## Implementation Details

### Core Components

**`main.py`** (FastAPI app, similar to Project 1)

- FastAPI application setup with static file serving
- Uses AsyncOpenAI client with base_url: "https://space.ai-builders.com/backend/v1"
- Loads SUPER_MIND_API_KEY from .env
- API endpoints for post generation

**`services/text_parser.py`** (Natural Language Parsing)

- `parse_meeting_info(text: str)` - Parse unstructured text to extract meeting information
- Uses LLM (gpt-5) to intelligently extract:
- Meeting dates (handles various formats)
- Zoom links (URLs or tinyurl)
- Meeting IDs (with or without spaces)
- Passcodes
- Returns list of meeting dictionaries with structured data
- Handles multiple meetings in single text input

**`services/post_generator.py`** (LLM-powered generation)

- `generate_post_with_llm(meeting_date, zoom_link, platform, post_type, zoom_meeting_id, zoom_passcode, use_search)` - Main LLM-powered post generation
- Uses AsyncOpenAI client (same setup as Project 1)
- Optional: Use search API tool to find best practices/examples (one iteration)
- Single LLM call with well-crafted prompt including:
- Meeting details (date, time, location, Zoom info)
- Post type (one week before vs one day before)
- Platform-specific formatting (Facebook vs LinkedIn)
- Example post format from brief
- Club constants (name, district, email, website, hashtags)
- Returns formatted post content ready for posting

**`services/schedule_calculator.py`**

- `calculate_meeting_dates(year, month)` - Find 2nd and 4th Tuesdays (legacy function)
- `calculate_posting_dates(meeting_date)` - Calculate one week before and one day before meeting
- Sets posting time to 10:00 AM ET
- Returns tuple of (one_week_before, one_day_before) datetime objects
- `get_all_posts_for_month(year, month)` - Generate all 4 posts for a month (legacy function)

**`services/api_integration.py`** (Optional)

- `post_to_linkedin(content, scheduled_time)` - LinkedIn API integration
- `post_to_facebook(content, scheduled_time)` - Facebook API integration
- Error handling and fallback to manual posting

**API Endpoints in `main.py`:**

- `POST /api/parse-and-generate` - **Main endpoint** for parsing and generating posts
- Accepts `ParseAndGenerateRequest` with `meeting_info_text` (unstructured text)
- Parses text using `text_parser.parse_meeting_info()`
- For each meeting found:
    - Calculates posting dates (one week before, one day before)
    - Generates Facebook post (one week before) → Auto-posts via API
    - Generates Facebook post (one day before) → Auto-posts via API
    - Generates LinkedIn post (one week before) → Copy-paste ready
    - Generates LinkedIn post (one day before) → Copy-paste ready
- Returns `ParseAndGenerateResponse` with:
    - `meetings_found`: Number of meetings detected
    - `posts`: All generated posts with Facebook posting status
    - `linkedin_posts`: Separate list for easy access
- `POST /api/generate-post` - Legacy endpoint for single post generation
- `POST /api/generate-month-posts` - Legacy endpoint for month-based generation
- `GET /api/meeting-dates/{year}/{month}` - Get 2nd and 4th Tuesday dates for a month

### Data Models

**Meeting Model:**

- date: datetime
- zoom_link: str
- zoom_meeting_id: str (optional, extracted)
- zoom_passcode: str (optional, extracted)

**ParseAndGenerateRequest:**

- meeting_info_text: str (unstructured text input)
- use_search: bool (optional enhancement)

**GeneratedPostWithStatus:**

- content: str (post text)
- platform: str (facebook/linkedin)
- meeting_date: str (ISO format)
- posting_date: str (ISO format)
- post_type: str (one_week_before/one_day_before)
- facebook_status: Optional[FacebookPostStatus]

**FacebookPostStatus:**

- success: bool
- post_id: Optional[str]
- error: Optional[str]
- scheduled_time: Optional[str]

**ParseAndGenerateResponse:**

- meetings_found: int
- posts: List[GeneratedPostWithStatus]
- linkedin_posts: List[PostResponse]

### Constants

- Meeting time: 12:00 PM – 1:00 PM (ET)
- In-person location: 600 Mountain Ave, Murray Hill, NJ
- Email: speakers2leaders@gmail.com
- Website: cosmopolitan.toastmastersclubs.org
- Posting time: 10:00 AM ET

## Technical Stack

- **Backend**: FastAPI (Python) - same setup as Project 1
- **LLM Integration**: AsyncOpenAI with custom base_url (same as Project 1)
- Model: gpt-5
- Base URL: "https://space.ai-builders.com/backend/v1"
- API Key: SUPER_MIND_API_KEY from .env
- Optional: Search API tool for one iteration (if needed)
- **Frontend**: HTML, CSS, JavaScript (single file like Project 1)
- **API Integration** (Optional): 
- LinkedIn: `python-linkedin-v2` or `requests` with OAuth2
- Facebook: `facebook-sdk` or `requests` with Graph API
- **Date handling**: `python-dateutil` for date calculations
- **Dependencies**: Same as Project 1 (fastapi, uvicorn, openai, httpx, python-dotenv) plus dateutil

## User Flow

1. User opens web application at `http://127.0.0.1:8000`
2. Pastes meeting information into single text area (e.g., dates, Zoom links, Meeting IDs, passcodes)
3. Optionally checks "Use search tool" for enhanced generation
4. Clicks "Generate Posts"
5. Backend calls `/api/parse-and-generate` endpoint:

- Text parser (LLM) extracts meeting information from unstructured text
- For each meeting found:
    - Calculate posting dates (one week before, one day before at 10 AM ET)
    - Generate Facebook post (one week before) → Auto-post via Facebook API
    - Generate Facebook post (one day before) → Auto-post via Facebook API
    - Generate LinkedIn post (one week before) → Ready for copy-paste
    - Generate LinkedIn post (one day before) → Ready for copy-paste

6. Display results:

- **Facebook Posts Section** (blue theme):
    - Shows all Facebook posts with prominent posting schedule box
    - Displays posting status (✅ Posted successfully / ⚠️ Not posted)
    - Includes post IDs and scheduled times when successful
- **LinkedIn Posts Section** (green theme):
    - Shows all LinkedIn posts with prominent posting schedule box
    - Copy buttons for each post
    - User manually schedules on LinkedIn using the displayed posting date/time

7. User copies LinkedIn posts and schedules manually on LinkedIn platform

## LLM Integration Details

The post generator will use the same LLM setup as Project 1:

- **Client**: AsyncOpenAI with custom base_url
- **Model**: gpt-5
- **Approach**: Single LLM call with comprehensive prompt including:
- Meeting information (date, time, location, Zoom details)
- Post type context (one week before vs one day before meeting)
- Platform-specific requirements (Facebook vs LinkedIn)
- Example format from the brief
- Club details (name, email, website, hashtags)
- **Optional Enhancement**: Use search API tool in one iteration to find Toastmasters best practices or example posts, then generate based on that context
- **Output**: Formatted post content ready for copy-paste or API scheduling

## API Integration Setup (Optional)

- LinkedIn: Requires OAuth 2.0 app credentials
- Facebook: Requires Page Access Token and App ID
- Configuration via environment variables
- Fallback to manual posting if credentials not configured

## Key Design Decisions

1. **Natural Language Input**: Single text area instead of multiple form fields - easier for users to paste meeting info
2. **LLM-Powered Parsing**: Uses LLM to intelligently extract meeting details from any text format
3. **Dual Platform Generation**: Always generates for both Facebook and LinkedIn (no platform selection needed)
4. **Automatic Facebook Posting**: Posts to Facebook automatically when API is configured, reducing manual work
5. **Manual LinkedIn Posting**: Provides copy-paste format since LinkedIn API setup is complex
6. **Prominent Schedule Display**: Large, highlighted posting schedule box makes it easy to see when to schedule LinkedIn posts
7. **Error Resilience**: Continues processing if one post fails, ensuring maximum output
8. **Status Tracking**: Shows Facebook posting results in real-time with clear visual indicators

## Example Usage

**Input:**

```javascript
January 13, 2026

https://tinyurl.com/yc5neaz6

Meeting ID: 886 1832 8340
Passcode: 541813

January 27, 2026

https://tinyurl.com/msccfd75

Meeting ID: 810 8890 5571
Passcode: 933565
```

**Output:**

- 2 meetings detected
- 8 posts generated (4 Facebook + 4 LinkedIn)
- Facebook posts automatically posted (if API configured)
- LinkedIn posts displayed with prominent posting schedules and copy buttons

## Future Enhancements

- Store meeting history
- Email notifications for posting reminders
- Bulk import for multiple months
- Post preview with actual formatting
- Edit posts before posting