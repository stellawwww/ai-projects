# Toastmasters PR Post Generator

A web application that automates the creation of social media posts for Toastmasters club meetings. Generate formatted Facebook and LinkedIn posts with suggested posting schedules using AI-powered content generation.

## Features

- **AI-Powered Post Generation**: Uses LLM to generate engaging, formatted social media posts
- **Automatic Schedule Calculation**: Automatically calculates 2nd and 4th Tuesday meeting dates and posting schedules
- **Multi-Platform Support**: Generate posts for both Facebook and LinkedIn
- **Copy-to-Clipboard**: Easy copy functionality for manual posting
- **Optional API Integration**: Support for LinkedIn and Facebook APIs for scheduled posting (optional)

## Setup

### Prerequisites

- Python 3.8 or higher
- API key from AI Builders platform (for LLM post generation)

### Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file from the example:
```bash
cp .env.example .env
```

4. Edit `.env` and add your `SUPER_MIND_API_KEY`:
```
SUPER_MIND_API_KEY=your_actual_api_key_here
```

### Running the Application

Start the FastAPI server:
```bash
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --reload
```

The application will be available at `http://127.0.0.1:8000`

## Usage

1. Open your browser and navigate to `http://127.0.0.1:8000`

2. Fill in the form:
   - Select the **Year** and **Month** for which you want to generate posts
   - Choose the **Platform** (Facebook or LinkedIn)
   - Enter the **Zoom Link** for the meetings
   - Optionally provide **Zoom Meeting ID** and **Passcode**
   - Optionally enable **Use search tool** for enhanced post generation (takes longer)

3. Click **"Generate All Posts for Month"**

4. The application will generate 4 posts:
   - Post 1: One week before the first meeting (2nd Tuesday)
   - Post 2: One day before the first meeting
   - Post 3: One week before the second meeting (4th Tuesday)
   - Post 4: One day before the second meeting

5. Each post will show:
   - The meeting date
   - Suggested posting date and time (10:00 AM ET)
   - The generated post content
   - A "Copy Post" button for easy copying

6. Copy each post and schedule it manually on your social media platform, or use the API integration (see below)

## API Integration (Optional)

### LinkedIn API Integration

To enable automatic posting to LinkedIn:

1. Create a LinkedIn app at [LinkedIn Developers](https://www.linkedin.com/developers/)
2. Get OAuth 2.0 credentials
3. Add to your `.env` file:
```
LINKEDIN_CLIENT_ID=your_client_id
LINKEDIN_CLIENT_SECRET=your_client_secret
LINKEDIN_ACCESS_TOKEN=your_access_token
LINKEDIN_ORG_ID=your_organization_id
```

**Note**: LinkedIn API integration requires proper OAuth flow and organization permissions. The current implementation provides a basic structure that may need customization based on your specific LinkedIn app setup.

### Facebook API Integration

To enable automatic posting to Facebook:

1. Create a Facebook App at [Facebook Developers](https://developers.facebook.com/)
2. Get a Page Access Token with appropriate permissions
3. Add to your `.env` file:
```
FACEBOOK_PAGE_ACCESS_TOKEN=your_page_access_token
FACEBOOK_PAGE_ID=your_page_id
```

**Note**: Facebook API integration requires:
- A Facebook Page (not a personal profile)
- Page Access Token with `pages_manage_posts` permission
- Proper app review if posting on behalf of others

### Manual Posting (Recommended)

If you don't configure API credentials, the application will work perfectly fine for manual posting:
1. Generate posts using the web interface
2. Copy each post using the "Copy Post" button
3. Paste into Facebook or LinkedIn
4. Schedule manually using the suggested posting dates/times

## API Endpoints

### Generate Month Posts
```
POST /api/generate-month-posts
```

Generate all 4 posts for a month.

**Request Body:**
```json
{
  "year": 2026,
  "month": 1,
  "platform": "facebook",
  "zoom_link": "tinyurl.com/4z7u4ac2",
  "zoom_meeting_id": "851 4679 5591",
  "zoom_passcode": "644178",
  "use_search": false
}
```

**Response:**
```json
{
  "posts": [
    {
      "content": "Generated post content...",
      "platform": "facebook",
      "meeting_date": "2026-01-13T12:00:00",
      "posting_date": "2026-01-06T10:00:00",
      "post_type": "one_week_before",
      "post_number": 1
    },
    ...
  ],
  "month": 1,
  "year": 2026
}
```

### Generate Single Post
```
POST /api/generate-post
```

Generate a single post for a specific meeting.

**Request Body:**
```json
{
  "meeting_date": "2026-01-13T12:00:00",
  "zoom_link": "tinyurl.com/4z7u4ac2",
  "platform": "facebook",
  "post_type": "one_week_before",
  "zoom_meeting_id": "851 4679 5591",
  "zoom_passcode": "644178",
  "use_search": false
}
```

### Get Meeting Dates
```
GET /api/meeting-dates/{year}/{month}
```

Get the calculated 2nd and 4th Tuesday dates for a month.

**Example:**
```
GET /api/meeting-dates/2026/1
```

## Club Information

The application is configured for:
- **Club Name**: Cosmopolitan Toastmasters
- **District**: District 83
- **Meeting Time**: 12:00 PM – 1:00 PM (ET)
- **In-Person Location**: 600 Mountain Ave, Murray Hill, NJ
- **Email**: speakers2leaders@gmail.com
- **Website**: cosmopolitan.toastmastersclubs.org

To customize for your club, edit the constants in `services/post_generator.py`.

## Project Structure

```
project/
├── main.py                     # FastAPI application
├── services/
│   ├── post_generator.py       # LLM-powered post generation
│   ├── schedule_calculator.py  # Date calculations
│   └── api_integration.py      # LinkedIn/Facebook API handlers
├── static/
│   └── index.html              # Web UI
├── requirements.txt
├── README.md
└── .env.example
```

## Troubleshooting

### "API key not configured" error
- Make sure you've created a `.env` file with your `SUPER_MIND_API_KEY`
- Check that the `.env` file is in the project root directory

### Posts not generating
- Check your internet connection (LLM API requires internet)
- Verify your API key is valid
- Check the browser console for error messages

### Date calculation issues
- Ensure you're using a valid year and month
- The application calculates based on the 2nd and 4th Tuesday of each month

## License

This project is for internal use by Cosmopolitan Toastmasters Club.

## Support

For issues or questions, contact: speakers2leaders@gmail.com


