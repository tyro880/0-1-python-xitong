from datetime import datetime, timedelta
import calendar

def get_month_grid(year, month):
    cal = calendar.Calendar(firstweekday=calendar.MONDAY)
    days = []
    
    for day in cal.itermonthdays2(year, month):
        day_num, weekday = day
        date = None
        
        if day_num == 0:
            if weekday == 0:
                first_day = datetime(year, month, 1)
                prev_month_days = calendar.monthrange(year, month-1 if month > 1 else 12)[1]
                date = datetime(year if month > 1 else year-1, month-1 if month > 1 else 12, prev_month_days)
            else:
                date = days[-1]['date'] + timedelta(days=1)
        else:
            date = datetime(year, month, day_num)
        
        is_current_month = day_num != 0
        date_str = date.strftime('%Y-%m-%d')
        
        days.append({
            'day': date.day,
            'date': date,
            'date_str': date_str,
            'weekday': weekday,
            'is_current_month': is_current_month
        })
    
    while len(days) < 42:
        last_date = days[-1]['date'] + timedelta(days=1)
        days.append({
            'day': last_date.day,
            'date': last_date,
            'date_str': last_date.strftime('%Y-%m-%d'),
            'weekday': (days[-1]['weekday'] + 1) % 7,
            'is_current_month': False
        })
    
    return days

def is_future_date(date_str, today=None):
    if today is None:
        today = datetime.now()
    today_str = today.strftime('%Y-%m-%d')
    return date_str > today_str

def is_today(date_str, today=None):
    if today is None:
        today = datetime.now()
    today_str = today.strftime('%Y-%m-%d')
    return date_str == today_str

def get_year_grid(year):
    year_data = []
    for month in range(1, 13):
        month_name = calendar.month_name[month]
        days = get_month_grid(year, month)
        year_data.append({
            'month': month,
            'month_name': month_name,
            'days': days
        })
    return year_data

def get_month_start_end(year, month):
    _, last_day = calendar.monthrange(year, month)
    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, last_day)
    return start_date, end_date

def get_month_dates(year, month):
    start_date, end_date = get_month_start_end(year, month)
    dates = []
    current = start_date
    while current <= end_date:
        dates.append(current.strftime('%Y-%m-%d'))
        current += timedelta(days=1)
    return dates
