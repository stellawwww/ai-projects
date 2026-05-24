"""Schedule calculator for Toastmasters meetings and posting dates."""
from datetime import datetime, timedelta
from typing import List, Tuple
import pytz


def calculate_meeting_dates(year: int, month: int) -> Tuple[datetime, datetime]:
    """
    Calculate the 2nd and 4th Tuesday of a given month.
    
    Args:
        year: Year (e.g., 2026)
        month: Month (1-12)
    
    Returns:
        Tuple of (2nd Tuesday, 4th Tuesday) as datetime objects
    """
    # Start from the first day of the month
    first_day = datetime(year, month, 1)
    
    # Find the first Tuesday
    days_until_first_tuesday = (1 - first_day.weekday()) % 7
    if days_until_first_tuesday == 0 and first_day.weekday() == 1:
        # First day is Tuesday
        first_tuesday = first_day
    else:
        first_tuesday = first_day + timedelta(days=days_until_first_tuesday)
    
    # 2nd Tuesday is 7 days after the first
    second_tuesday = first_tuesday + timedelta(days=7)
    
    # 4th Tuesday is 14 days after the second
    fourth_tuesday = second_tuesday + timedelta(days=14)
    
    return second_tuesday, fourth_tuesday


def calculate_posting_dates(meeting_date: datetime) -> Tuple[datetime, datetime]:
    """
    Calculate posting dates: one week before and one day before the meeting.
    Posting time is 10:00 AM ET.
    
    Args:
        meeting_date: The meeting date (timezone-naive or timezone-aware)
    
    Returns:
        Tuple of (one_week_before, one_day_before) as timezone-aware datetime objects at 10:00 AM ET
    """
    # Get Eastern Time timezone
    et_tz = pytz.timezone('US/Eastern')
    
    # If meeting_date is timezone-naive, assume it's in ET
    if meeting_date.tzinfo is None:
        meeting_date_et = et_tz.localize(meeting_date.replace(hour=0, minute=0, second=0, microsecond=0))
    else:
        # Convert to ET if it's in another timezone
        meeting_date_et = meeting_date.astimezone(et_tz).replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Set posting time to 10:00 AM ET on the meeting date
    posting_time = meeting_date_et.replace(hour=10, minute=0, second=0, microsecond=0)
    
    # One week before (7 days)
    one_week_before = posting_time - timedelta(days=7)
    
    # One day before
    one_day_before = posting_time - timedelta(days=1)
    
    return one_week_before, one_day_before


def convert_et_to_utc(dt: datetime) -> datetime:
    """
    Convert Eastern Time datetime to UTC.
    
    Args:
        dt: datetime object in ET (timezone-aware or timezone-naive)
    
    Returns:
        datetime object in UTC (timezone-aware)
    """
    et_tz = pytz.timezone('US/Eastern')
    
    # If timezone-naive, assume it's ET
    if dt.tzinfo is None:
        dt_et = et_tz.localize(dt)
    else:
        # If already timezone-aware, convert to ET first
        dt_et = dt.astimezone(et_tz)
    
    # Convert to UTC
    return dt_et.astimezone(pytz.UTC)


def get_all_posts_for_month(year: int, month: int) -> List[dict]:
    """
    Get all 4 posting dates for a month.
    
    Returns a list of dictionaries with:
    - meeting_date: The actual meeting date
    - posting_date: When to post
    - post_type: "one_week_before" or "one_day_before"
    - post_number: 1, 2, 3, or 4
    
    Args:
        year: Year (e.g., 2026)
        month: Month (1-12)
    
    Returns:
        List of post schedule dictionaries
    """
    first_meeting, second_meeting = calculate_meeting_dates(year, month)
    
    posts = []
    
    # Posts for first meeting
    one_week_before_1, one_day_before_1 = calculate_posting_dates(first_meeting)
    posts.append({
        "meeting_date": first_meeting,
        "posting_date": one_week_before_1,
        "post_type": "one_week_before",
        "post_number": 1
    })
    posts.append({
        "meeting_date": first_meeting,
        "posting_date": one_day_before_1,
        "post_type": "one_day_before",
        "post_number": 2
    })
    
    # Posts for second meeting
    one_week_before_2, one_day_before_2 = calculate_posting_dates(second_meeting)
    posts.append({
        "meeting_date": second_meeting,
        "posting_date": one_week_before_2,
        "post_type": "one_week_before",
        "post_number": 3
    })
    posts.append({
        "meeting_date": second_meeting,
        "posting_date": one_day_before_2,
        "post_type": "one_day_before",
        "post_number": 4
    })
    
    return posts

