from datetime import datetime, timedelta
from calendar_utils import get_month_dates

def get_checkin_set(checkins):
    return set(checkins)

def calculate_current_streak(checkins, today=None):
    if today is None:
        today = datetime.now()
    
    today_str = today.strftime('%Y-%m-%d')
    checkin_set = get_checkin_set(checkins)
    
    if today_str not in checkin_set:
        yesterday = today - timedelta(days=1)
        yesterday_str = yesterday.strftime('%Y-%m-%d')
        if yesterday_str not in checkin_set:
            return 0
    
    streak = 0
    current_date = today
    
    while True:
        date_str = current_date.strftime('%Y-%m-%d')
        if date_str in checkin_set:
            streak += 1
            current_date -= timedelta(days=1)
        else:
            break
    
    return streak

def calculate_longest_streak(checkins):
    if not checkins:
        return 0
    
    sorted_checkins = sorted(checkins)
    longest = 1
    current = 1
    
    for i in range(1, len(sorted_checkins)):
        prev_date = datetime.strptime(sorted_checkins[i-1], '%Y-%m-%d')
        curr_date = datetime.strptime(sorted_checkins[i], '%Y-%m-%d')
        
        if (curr_date - prev_date).days == 1:
            current += 1
            longest = max(longest, current)
        else:
            current = 1
    
    return longest

def calculate_month_completion(checkins, year, month):
    month_dates = get_month_dates(year, month)
    total_days = len(month_dates)
    
    if total_days == 0:
        return 0.0
    
    checkin_set = get_checkin_set(checkins)
    completed_days = 0
    
    for date_str in month_dates:
        if date_str in checkin_set:
            completed_days += 1
    
    return (completed_days / total_days) * 100

def get_streak_statistics(checkins, year, month):
    today = datetime.now()
    
    current_streak = calculate_current_streak(checkins, today)
    longest_streak = calculate_longest_streak(checkins)
    month_completion = calculate_month_completion(checkins, year, month)
    
    checkin_set = get_checkin_set(checkins)
    today_str = today.strftime('%Y-%m-%d')
    is_checked_today = today_str in checkin_set
    
    return {
        'current_streak': current_streak,
        'longest_streak': longest_streak,
        'month_completion': round(month_completion, 1),
        'total_checkins': len(checkins),
        'is_checked_today': is_checked_today
    }
