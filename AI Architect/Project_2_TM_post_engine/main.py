"""FastAPI application for Toastmasters PR Post Generator."""
import os
from datetime import datetime
from typing import Optional, List
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from services.post_generator import generate_post_with_llm
from services.schedule_calculator import calculate_posting_dates, get_all_posts_for_month, calculate_meeting_dates
from services.text_parser import parse_meeting_info
from services.api_integration import post_to_facebook, is_facebook_configured

app = FastAPI(title="Toastmasters PR Post Generator")

# Serve static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def read_root():
    """Serve the main web interface."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found. Please create static/index.html"}


# Load environment variables from .env
load_dotenv()


# Request/Response Models
class GeneratePostRequest(BaseModel):
    meeting_date: str  # ISO format date string
    zoom_link: str
    platform: str = "facebook"  # "facebook" or "linkedin"
    post_type: str  # "one_week_before" or "one_day_before"
    zoom_meeting_id: Optional[str] = None
    zoom_passcode: Optional[str] = None
    use_search: bool = False


class GenerateMonthPostsRequest(BaseModel):
    year: int
    month: int  # 1-12
    zoom_link: str
    platform: str = "facebook"
    zoom_meeting_id: Optional[str] = None
    zoom_passcode: Optional[str] = None
    use_search: bool = False


class PostResponse(BaseModel):
    content: str
    platform: str
    meeting_date: str
    posting_date: str
    post_type: str
    post_number: Optional[int] = None


class MonthPostsResponse(BaseModel):
    posts: List[PostResponse]
    month: int
    year: int


class ParseAndGenerateRequest(BaseModel):
    meeting_info_text: str
    use_search: bool = False


class FacebookPostStatus(BaseModel):
    success: bool
    pending_approval: bool = True  # True if post is waiting for approval
    post_id: Optional[str] = None
    error: Optional[str] = None
    scheduled_time: Optional[str] = None


class GeneratedPostWithStatus(BaseModel):
    content: str
    platforms: List[str]  # ["facebook", "linkedin"] - both platforms use same content
    meeting_date: str
    posting_date: str
    post_type: str
    facebook_status: Optional[FacebookPostStatus] = None


class ApprovePostRequest(BaseModel):
    content: str
    posting_date: str  # ISO format with timezone
    meeting_date: str  # ISO format for reference


class ParseAndGenerateResponse(BaseModel):
    meetings_found: int
    posts: List[GeneratedPostWithStatus]  # 2 posts per meeting (one week before, one day before)


@app.post("/api/generate-post", response_model=PostResponse)
async def generate_post(request: GeneratePostRequest):
    """
    Generate a single social media post.
    
    Args:
        request: Post generation request with meeting details
    
    Returns:
        Generated post content with metadata
    """
    try:
        # Parse meeting date
        meeting_date = datetime.fromisoformat(request.meeting_date.replace("Z", "+00:00"))
        if meeting_date.tzinfo:
            meeting_date = meeting_date.replace(tzinfo=None)
        
        # Generate post using LLM
        post_content = await generate_post_with_llm(
            meeting_date=meeting_date,
            zoom_link=request.zoom_link,
            platform=request.platform,
            post_type=request.post_type,
            zoom_meeting_id=request.zoom_meeting_id,
            zoom_passcode=request.zoom_passcode,
            use_search=request.use_search
        )
        
        # Calculate posting date based on post_type
        one_week_before, one_day_before = calculate_posting_dates(meeting_date)
        posting_date = one_day_before if request.post_type == "one_day_before" else one_week_before
        
        return PostResponse(
            content=post_content,
            platform=request.platform,
            meeting_date=meeting_date.isoformat(),
            posting_date=posting_date.isoformat(),
            post_type=request.post_type
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating post: {str(e)}")


@app.post("/api/generate-month-posts", response_model=MonthPostsResponse)
async def generate_month_posts(request: GenerateMonthPostsRequest):
    """
    Generate all 4 posts for a month (2 meetings × 2 posts each).
    
    Args:
        request: Month posts generation request
    
    Returns:
        List of all 4 generated posts with their schedules
    """
    try:
        # Validate month
        if not (1 <= request.month <= 12):
            raise HTTPException(status_code=400, detail="Month must be between 1 and 12")
        
        # Get posting schedule for the month
        post_schedules = get_all_posts_for_month(request.year, request.month)
        
        # Generate posts
        generated_posts = []
        for schedule in post_schedules:
            try:
                post_content = await generate_post_with_llm(
                    meeting_date=schedule["meeting_date"],
                    zoom_link=request.zoom_link,
                    platform=request.platform,
                    post_type=schedule["post_type"],
                    zoom_meeting_id=request.zoom_meeting_id,
                    zoom_passcode=request.zoom_passcode,
                    use_search=request.use_search
                )
                
                generated_posts.append(PostResponse(
                    content=post_content,
                    platform=request.platform,
                    meeting_date=schedule["meeting_date"].isoformat(),
                    posting_date=schedule["posting_date"].isoformat(),
                    post_type=schedule["post_type"],
                    post_number=schedule["post_number"]
                ))
            except Exception as e:
                # Continue with other posts even if one fails
                print(f"Error generating post {schedule['post_number']}: {e}")
                continue
        
        if not generated_posts:
            raise HTTPException(status_code=500, detail="Failed to generate any posts")
        
        return MonthPostsResponse(
            posts=generated_posts,
            month=request.month,
            year=request.year
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating month posts: {str(e)}")


@app.post("/api/parse-and-generate", response_model=ParseAndGenerateResponse)
async def parse_and_generate(request: ParseAndGenerateRequest):
    """
    Main endpoint: Parse text input and generate all posts.
    
    Parses unstructured meeting information and generates posts that work for both 
    Facebook and LinkedIn. Each meeting generates 2 posts:
    - One post scheduled a week prior to the meeting
    - Another post scheduled a day prior to the meeting
    
    Both Facebook and LinkedIn will post the same content and schedule.
    
    Args:
        request: Contains meeting_info_text (unstructured text)
    
    Returns:
        All generated posts with Facebook posting status (LinkedIn posts can be copied manually)
    """
    try:
        # Parse meeting information from text
        meetings = await parse_meeting_info(request.meeting_info_text)
        
        if not meetings:
            raise HTTPException(status_code=400, detail="No meetings found in the provided text")
        
        all_posts = []
        
        # Generate posts for each meeting
        for meeting_idx, meeting in enumerate(meetings):
            meeting_date = meeting["date"]
            zoom_link = meeting["zoom_link"]
            zoom_meeting_id = meeting.get("zoom_meeting_id")
            zoom_passcode = meeting.get("zoom_passcode")
            
            # Calculate posting dates
            one_week_before, one_day_before = calculate_posting_dates(meeting_date)
            
            # Generate posts for both timeframes (one week before, one day before)
            post_configs = [
                ("one_week_before", one_week_before),
                ("one_day_before", one_day_before)
            ]
            
            for post_type, posting_date in post_configs:
                # Generate one post that works for both Facebook and LinkedIn
                try:
                    post_content = await generate_post_with_llm(
                        meeting_date=meeting_date,
                        zoom_link=zoom_link,
                        platform="both",  # Generate content suitable for both platforms
                        post_type=post_type,
                        zoom_meeting_id=zoom_meeting_id,
                        zoom_passcode=zoom_passcode,
                        use_search=request.use_search
                    )
                    
                    # Don't auto-post - wait for user approval
                    facebook_status = FacebookPostStatus(
                        success=False,
                        pending_approval=True,
                        error=None if is_facebook_configured() else "Facebook API not configured"
                    )
                    
                    all_posts.append(GeneratedPostWithStatus(
                        content=post_content,
                        platforms=["facebook", "linkedin"],  # Same content for both platforms
                        meeting_date=meeting_date.isoformat(),
                        posting_date=posting_date.isoformat(),
                        post_type=post_type,
                        facebook_status=facebook_status
                    ))
                except Exception as e:
                    print(f"Error generating post: {e}")
                    # Continue with other posts
                    pass
        
        if not all_posts:
            raise HTTPException(status_code=500, detail="Failed to generate any posts")
        
        return ParseAndGenerateResponse(
            meetings_found=len(meetings),
            posts=all_posts
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing and generating posts: {str(e)}")


@app.post("/api/approve-and-post-facebook", response_model=FacebookPostStatus)
async def approve_and_post_facebook(request: ApprovePostRequest):
    """
    Approve and post a Facebook post.
    
    Args:
        request: Contains post content and posting date
    
    Returns:
        Facebook posting status
    """
    try:
        import pytz
        
        # Parse posting date (should be timezone-aware ISO format)
        posting_date_str = request.posting_date.replace("Z", "+00:00")
        
        # Try to parse as ISO format
        try:
            posting_date = datetime.fromisoformat(posting_date_str)
        except ValueError:
            # Fallback: try parsing without timezone info
            try:
                posting_date = datetime.fromisoformat(request.posting_date)
            except ValueError:
                raise ValueError(f"Invalid date format: {request.posting_date}")
        
        # If timezone-naive, assume ET (since posting dates are calculated in ET)
        if posting_date.tzinfo is None:
            et_tz = pytz.timezone('US/Eastern')
            posting_date = et_tz.localize(posting_date)
        
        # Post to Facebook
        fb_result = await post_to_facebook(request.content, posting_date)
        
        return FacebookPostStatus(
            success=fb_result.get("success", False),
            pending_approval=False,
            post_id=fb_result.get("post_id"),
            error=fb_result.get("error"),
            scheduled_time=fb_result.get("scheduled_time") or (posting_date.isoformat() if fb_result.get("success") else None)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error posting to Facebook: {str(e)}")


@app.get("/api/meeting-dates/{year}/{month}")
async def get_meeting_dates(year: int, month: int):
    """
    Get the 2nd and 4th Tuesday meeting dates for a given month.
    
    Args:
        year: Year (e.g., 2026)
        month: Month (1-12)
    
    Returns:
        Dictionary with meeting dates
    """
    try:
        if not (1 <= month <= 12):
            raise HTTPException(status_code=400, detail="Month must be between 1 and 12")
        
        first_meeting, second_meeting = calculate_meeting_dates(year, month)
        
        return {
            "year": year,
            "month": month,
            "first_meeting": first_meeting.isoformat(),
            "second_meeting": second_meeting.isoformat(),
            "first_meeting_formatted": first_meeting.strftime("%A, %B %d, %Y"),
            "second_meeting_formatted": second_meeting.strftime("%A, %B %d, %Y")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calculating meeting dates: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

