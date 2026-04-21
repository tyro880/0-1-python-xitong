from flask import Blueprint, render_template, request, redirect, url_for, jsonify
from datetime import datetime
from db import (
    get_all_habits, get_habit, create_habit, toggle_checkin,
    get_checkins_for_date_range, get_all_tags, get_tags_for_habit,
    get_habits_by_tags, update_habit, get_week_start_end,
    get_weekly_checkins, get_past_weeks_data, migrate_existing_data
)
from calendar_utils import (
    get_month_grid, get_year_grid, is_future_date, get_month_start_end
)
from streak import get_streak_statistics, get_checkin_set

main = Blueprint('main', __name__)

def calculate_weekly_progress(habit, today=None):
    if today is None:
        today = datetime.now()
    
    week_start, week_end = get_week_start_end(today)
    weekly_checkins = get_weekly_checkins(habit['id'], week_start, week_end)
    
    completed_days = len(weekly_checkins)
    weekly_goal = habit.get('weekly_goal', 5)
    
    if weekly_goal == 0:
        percentage = 0
    else:
        percentage = (completed_days / weekly_goal) * 100
    
    return {
        'completed_days': completed_days,
        'weekly_goal': weekly_goal,
        'percentage': min(percentage, 100)
    }

def calculate_weekly_completion_rates(habit_id, weeks_count=4):
    weeks_data = get_past_weeks_data(habit_id, weeks_count=weeks_count)
    habit = get_habit(habit_id)
    weekly_goal = habit.get('weekly_goal', 5) if habit else 5
    
    rates = []
    for week in weeks_data:
        if weekly_goal == 0:
            rate = 0.0
        else:
            rate = (week['checkins_count'] / weekly_goal) * 100
        rates.append({
            'week_num': week['week_num'],
            'week_label': week['week_label'],
            'checkins_count': week['checkins_count'],
            'weekly_goal': weekly_goal,
            'completion_rate': min(rate, 100)
        })
    
    return rates

def calculate_achievement_rates(habit_id):
    habit = get_habit(habit_id)
    if not habit:
        return {
            'current_week_rate': 0.0,
            'four_week_average': 0.0
        }
    
    weekly_goal = habit.get('weekly_goal', 5)
    today = datetime.now()
    
    week_start, week_end = get_week_start_end(today)
    weekly_checkins = get_weekly_checkins(habit_id, week_start, week_end)
    current_completed = len(weekly_checkins)
    
    if weekly_goal == 0:
        current_week_rate = 0.0
    else:
        current_week_rate = (current_completed / weekly_goal) * 100
    
    past_rates = calculate_weekly_completion_rates(habit_id, weeks_count=4)
    
    if len(past_rates) > 0:
        four_week_average = sum(r['completion_rate'] for r in past_rates) / len(past_rates)
    else:
        four_week_average = 0.0
    
    return {
        'current_week_rate': round(current_week_rate, 1),
        'four_week_average': round(four_week_average, 1),
        'current_completed': current_completed,
        'weekly_goal': weekly_goal
    }

@main.route('/')
def index():
    today = datetime.now()
    year = today.year
    month = today.month
    
    tag_ids = request.args.getlist('tags', type=int)
    
    if tag_ids:
        habits = get_habits_by_tags(tag_ids)
    else:
        habits = get_all_habits()
    
    all_tags = get_all_tags()
    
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
        
        habit_tags = get_tags_for_habit(habit_id)
        
        weekly_progress = calculate_weekly_progress(habit, today)
        
        habits_data.append({
            'habit': habit,
            'days': days,
            'stats': stats,
            'year': year,
            'month': month,
            'tags': habit_tags,
            'weekly_progress': weekly_progress
        })
    
    return render_template(
        'index.html', 
        habits_data=habits_data, 
        today=today,
        all_tags=all_tags,
        selected_tags=tag_ids
    )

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
    
    habit_tags = get_tags_for_habit(habit_id)
    habit_tag_ids = [t['id'] for t in habit_tags]
    
    all_tags = get_all_tags()
    
    weeks_data = get_past_weeks_data(habit_id, weeks_count=8)
    
    achievement_rates = calculate_achievement_rates(habit_id)
    
    return render_template(
        'detail.html', 
        habit=habit, 
        year_data=year_data, 
        stats=stats,
        year=year,
        today=today,
        tags=habit_tags,
        habit_tag_ids=habit_tag_ids,
        all_tags=all_tags,
        weeks_data=weeks_data,
        achievement_rates=achievement_rates
    )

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
    weekly_goal = request.form.get('weekly_goal', 5, type=int)
    tag_ids = request.form.getlist('tags', type=int)
    
    weekly_goal = max(1, min(7, weekly_goal))
    
    if name:
        create_habit(name, color, weekly_goal, tag_ids)
    
    return redirect(url_for('main.index'))

@main.route('/update/<int:habit_id>', methods=['POST'])
def update(habit_id):
    habit = get_habit(habit_id)
    if not habit:
        return jsonify({'success': False, 'error': 'Habit not found'})
    
    name = request.form.get('name', '').strip()
    color = request.form.get('color')
    weekly_goal = request.form.get('weekly_goal', type=int)
    tags_str = request.form.get('tags', '')
    
    tag_ids = []
    if tags_str:
        tag_ids = [int(t.strip()) for t in tags_str.split(',') if t.strip()]
    
    update_kwargs = {}
    if name:
        update_kwargs['name'] = name
    if color:
        update_kwargs['color'] = color
    if weekly_goal is not None:
        update_kwargs['weekly_goal'] = max(1, min(7, weekly_goal))
    if tag_ids:
        update_kwargs['tag_ids'] = tag_ids
    
    update_habit(habit_id, **update_kwargs)
    
    return redirect(url_for('main.habit_detail', habit_id=habit_id))

@main.route('/api/tags')
def api_tags():
    tags = get_all_tags()
    return jsonify({'success': True, 'tags': tags})

@main.route('/api/habit/<int:habit_id>/tags')
def api_habit_tags(habit_id):
    tags = get_tags_for_habit(habit_id)
    return jsonify({'success': True, 'tags': tags})

@main.route('/api/habit/<int:habit_id>/weekly-progress')
def api_weekly_progress(habit_id):
    habit = get_habit(habit_id)
    if not habit:
        return jsonify({'success': False, 'error': 'Habit not found'})
    
    progress = calculate_weekly_progress(habit)
    return jsonify({'success': True, 'progress': progress})

@main.route('/api/habit/<int:habit_id>/weeks-data')
def api_weeks_data(habit_id):
    habit = get_habit(habit_id)
    if not habit:
        return jsonify({'success': False, 'error': 'Habit not found'})
    
    weeks_data = get_past_weeks_data(habit_id, weeks_count=8)
    return jsonify({
        'success': True, 
        'weeks_data': weeks_data,
        'weekly_goal': habit.get('weekly_goal', 5)
    })

@main.route('/api/habit/<int:habit_id>/achievement-rates')
def api_achievement_rates(habit_id):
    rates = calculate_achievement_rates(habit_id)
    return jsonify({'success': True, 'rates': rates})

@main.route('/migrate', methods=['POST'])
def migrate():
    migrate_existing_data()
    return jsonify({'success': True, 'message': 'Migration completed'})
