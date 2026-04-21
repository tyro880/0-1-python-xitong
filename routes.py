from flask import Blueprint, render_template, request, redirect, url_for, jsonify
from datetime import datetime
from db import (
    get_all_habits, get_habit, create_habit, toggle_checkin,
    get_checkins_for_date_range
)
from calendar_utils import (
    get_month_grid, get_year_grid, is_future_date, get_month_start_end
)
from streak import get_streak_statistics, get_checkin_set

main = Blueprint('main', __name__)

@main.route('/')
def index():
    today = datetime.now()
    year = today.year
    month = today.month
    
    habits = get_all_habits()
    habits_data = []
    
    start_date, end_date = get_month_start_end(year, month)
    year_start = datetime(year, 1, 1)
    year_end = datetime(year, 12, 31)
    
    for habit in habits:
        habit_id = habit['id']
        
        month_checkins = get_checkins_for_date_range(
            habit_id,
            start_date.strftime('%Y-%m-%d'),
            end_date.strftime('%Y-%m-%d')
        )
        year_checkins = get_checkins_for_date_range(
            habit_id,
            year_start.strftime('%Y-%m-%d'),
            year_end.strftime('%Y-%m-%d')
        )
        
        days = get_month_grid(year, month)
        checkin_set = get_checkin_set(month_checkins)
        
        for day in days:
            day['checked'] = day['date_str'] in checkin_set
            day['is_future'] = is_future_date(day['date_str'], today)
        
        stats = get_streak_statistics(year_checkins, year, month)
        
        habits_data.append({
            'habit': habit,
            'days': days,
            'stats': stats,
            'year': year,
            'month': month
        })
    
    return render_template('index.html', habits_data=habits_data, today=today)

@main.route('/habit/<int:habit_id>')
def habit_detail(habit_id):
    habit = get_habit(habit_id)
    if not habit:
        return redirect(url_for('main.index'))
    
    today = datetime.now()
    year = today.year
    
    year_data = get_year_grid(year)
    year_start = datetime(year, 1, 1)
    year_end = datetime(year, 12, 31)
    
    checkins = get_checkins_for_date_range(
        habit_id,
        year_start.strftime('%Y-%m-%d'),
        year_end.strftime('%Y-%m-%d')
    )
    checkin_set = get_checkin_set(checkins)
    
    for month_data in year_data:
        for day in month_data['days']:
            day['checked'] = day['date_str'] in checkin_set
            day['is_future'] = is_future_date(day['date_str'], today)
    
    stats = get_streak_statistics(checkins, today.year, today.month)
    
    return render_template('detail.html', 
                         habit=habit, 
                         year_data=year_data, 
                         stats=stats,
                         year=year,
                         today=today)

@main.route('/toggle/<int:habit_id>/<date_str>', methods=['POST'])
def toggle(habit_id, date_str):
    if is_future_date(date_str):
        return jsonify({'success': False, 'error': 'Cannot check future dates'})
    
    habit = get_habit(habit_id)
    if not habit:
        return jsonify({'success': False, 'error': 'Habit not found'})
    
    is_checked = toggle_checkin(habit_id, date_str)
    
    return jsonify({
        'success': True,
        'checked': is_checked,
        'color': habit['color']
    })

@main.route('/create', methods=['POST'])
def create():
    name = request.form.get('name', '').strip()
    color = request.form.get('color', '#2ecc71').strip()
    
    if name:
        create_habit(name, color)
    
    return redirect(url_for('main.index'))
