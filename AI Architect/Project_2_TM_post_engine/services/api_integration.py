"""Optional API integration for LinkedIn and Facebook posting."""
import os
from datetime import datetime, timedelta
from typing import Optional
from dotenv import load_dotenv
import httpx
import pytz
from services.schedule_calculator import convert_et_to_utc

load_dotenv()

# LinkedIn API credentials (optional)
LINKEDIN_CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID")
LINKEDIN_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET")
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
LINKEDIN_ORG_ID = os.getenv("LINKEDIN_ORG_ID")  # Organization/Page ID

# Facebook API credentials (optional)
FACEBOOK_PAGE_ACCESS_TOKEN = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")


async def post_to_linkedin(content: str, scheduled_time: Optional[datetime] = None) -> dict:
    """
    Post content to LinkedIn using the LinkedIn API.
    
    Args:
        content: The post content
        scheduled_time: Optional scheduled time (if None, posts immediately)
    
    Returns:
        Response dictionary with success status and post ID
    """
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_ORG_ID:
        return {
            "success": False,
            "error": "LinkedIn API credentials not configured",
            "fallback": "manual"
        }
    
    try:
        # LinkedIn API endpoint for posting
        url = "https://api.linkedin.com/v2/ugcPosts"
        
        headers = {
            "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }
        
        # Build the post payload
        # Note: LinkedIn API structure may vary - this is a basic example
        payload = {
            "author": f"urn:li:organization:{LINKEDIN_ORG_ID}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": content
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        
        # If scheduled_time is provided, add scheduling (requires LinkedIn scheduling API)
        # Note: LinkedIn scheduling may require additional API endpoints
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()
            
            return {
                "success": True,
                "post_id": result.get("id"),
                "platform": "linkedin"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "fallback": "manual"
        }


def validate_facebook_credentials() -> tuple[bool, Optional[str]]:
    """
    Validate Facebook API credentials are configured.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not FACEBOOK_PAGE_ACCESS_TOKEN:
        return False, "FACEBOOK_PAGE_ACCESS_TOKEN not configured"
    if not FACEBOOK_PAGE_ID:
        return False, "FACEBOOK_PAGE_ID not configured"
    return True, None


def validate_scheduled_time(scheduled_time: datetime) -> tuple[bool, Optional[str]]:
    """
    Validate that scheduled time meets Facebook requirements.
    Facebook requires scheduled posts to be:
    - At least 10 minutes in the future
    - No more than 30 days in the future
    
    Args:
        scheduled_time: The scheduled datetime (timezone-aware)
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    now_utc = datetime.now(pytz.UTC)
    
    # Convert scheduled_time to UTC if needed
    if scheduled_time.tzinfo is None:
        return False, "Scheduled time must be timezone-aware"
    
    scheduled_utc = scheduled_time.astimezone(pytz.UTC)
    
    # Check minimum time (10 minutes)
    min_time = now_utc + timedelta(minutes=10)
    if scheduled_utc < min_time:
        return False, f"Scheduled time must be at least 10 minutes in the future. Earliest: {min_time.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    
    # Check maximum time (30 days)
    max_time = now_utc + timedelta(days=30)
    if scheduled_utc > max_time:
        return False, f"Scheduled time cannot be more than 30 days in the future. Latest: {max_time.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    
    return True, None


async def post_to_facebook(content: str, scheduled_time: Optional[datetime] = None) -> dict:
    """
    Post content to Facebook using the Facebook Graph API.
    
    Args:
        content: The post content
        scheduled_time: Optional scheduled time in ET (timezone-aware datetime)
                       If None, posts immediately
    
    Returns:
        Response dictionary with success status and post ID
    """
    # Validate credentials
    is_valid, error = validate_facebook_credentials()
    if not is_valid:
        return {
            "success": False,
            "error": error,
            "fallback": "manual"
        }
    
    try:
        # Facebook Graph API endpoint
        url = f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/feed"
        
        params = {
            "message": content,
            "access_token": FACEBOOK_PAGE_ACCESS_TOKEN
        }
        
        # If scheduled_time is provided, add scheduling
        if scheduled_time:
            # Validate scheduled time
            is_valid, error = validate_scheduled_time(scheduled_time)
            if not is_valid:
                return {
                    "success": False,
                    "error": error,
                    "fallback": "manual"
                }
            
            # Convert ET to UTC for Facebook API
            scheduled_utc = convert_et_to_utc(scheduled_time)
            
            # Facebook uses Unix timestamp (seconds) for scheduling
            params["published"] = "false"
            params["scheduled_publish_time"] = int(scheduled_utc.timestamp())
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, params=params)
            
            # Try to get detailed error message from response
            if not response.is_success:
                try:
                    error_data = response.json()
                    error_msg = error_data.get("error", {}).get("message", f"HTTP {response.status_code}")
                    error_code = error_data.get("error", {}).get("code", "")
                    if error_code:
                        error_msg = f"{error_msg} (code: {error_code})"
                except:
                    error_msg = f"HTTP {response.status_code}: {response.text[:200]}"
                
                return {
                    "success": False,
                    "error": error_msg,
                    "fallback": "manual"
                }
            
            result = response.json()
            
            return {
                "success": True,
                "post_id": result.get("id"),
                "platform": "facebook",
                "scheduled": scheduled_time is not None,
                "scheduled_time": scheduled_time.isoformat() if scheduled_time else None
            }
    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "Request timeout - Facebook API did not respond in time",
            "fallback": "manual"
        }
    except httpx.RequestError as e:
        return {
            "success": False,
            "error": f"Network error: {str(e)}",
            "fallback": "manual"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "fallback": "manual"
        }


def is_linkedin_configured() -> bool:
    """Check if LinkedIn API is configured."""
    return bool(LINKEDIN_ACCESS_TOKEN and LINKEDIN_ORG_ID)


def is_facebook_configured() -> bool:
    """Check if Facebook API is configured."""
    return bool(FACEBOOK_PAGE_ACCESS_TOKEN and FACEBOOK_PAGE_ID)

