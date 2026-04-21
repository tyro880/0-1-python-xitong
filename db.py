import sqlite3
import os
from datetime import datetime, timedelta
import random

DB_PATH = 'habits.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            color TEXT NOT NULL,
            created_at TEXT NOT NULL,
            weekly_goal INTEGER DEFAULT 5
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            color TEXT NOT NULL DEFAULT '#6a737d'
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS habit_tags (
            habit_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            FOREIGN KEY (habit_id) REFERENCES habits (id),
            FOREIGN KEY (tag_id) REFERENCES tags (id),
            PRIMARY KEY (habit_id, tag_id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (habit_id) REFERENCES habits (id),
            UNIQUE (habit_id, date)
        )
    ''')
    
    try:
        cursor.execute('ALTER TABLE habits ADD COLUMN weekly_goal INTEGER DEFAULT 5')
    except:
        pass
    
    cursor.execute('SELECT COUNT(*) as count FROM habits')
    count = cursor.fetchone()['count']
    
    if count == 0:
        seed_data(cursor)
    
    conn.commit()
    conn.close()

def seed_data(cursor):
    today = datetime.now()
    
    sample_tags = [
        ('学习', '#3498db'),
        ('健康', '#2ecc71'),
        ('工作', '#e74c3c'),
        ('生活', '#9b59b6')
    ]
    
    for name, color in sample_tags:
        cursor.execute(
            'INSERT OR IGNORE INTO tags (name, color) VALUES (?, ?)',
            (name, color)
        )
    
    cursor.execute('SELECT id, name FROM tags')
    tags = {row['name']: row['id'] for row in cursor.fetchall()}
    
    sample_habits = [
        ('阅读', '#2ecc71', 5, ['学习']),
        ('运动', '#3498db', 4, ['健康']),
        ('早起', '#e74c3c', 6, ['健康']),
        ('冥想', '#9b59b6', 3, ['健康']),
        ('喝水', '#f39c12', 7, ['健康'])
    ]
    
    for name, color, weekly_goal, habit_tags in sample_habits:
        created_at = (today - timedelta(days=365)).strftime('%Y-%m-%d')
        cursor.execute(
            'INSERT INTO habits (name, color, created_at, weekly_goal) VALUES (?, ?, ?, ?)',
            (name, color, created_at, weekly_goal)
        )
        habit_id = cursor.lastrowid
        
        for tag_name in habit_tags:
            if tag_name in tags:
                cursor.execute(
                    'INSERT INTO habit_tags (habit_id, tag_id) VALUES (?, ?)',
                    (habit_id, tags[tag_name])
                )
        
        start_date = today - timedelta(days=90)
        current_date = start_date
        
        while current_date <= today:
            if random.random() > 0.3:
                date_str = current_date.strftime('%Y-%m-%d')
                cursor.execute(
                    'INSERT INTO checkins (habit_id, date, created_at) VALUES (?, ?, ?)',
                    (habit_id, date_str, date_str)
                )
            current_date += timedelta(days=1)

def get_habit(habit_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM habits WHERE id = ?', (habit_id,))
    habit = cursor.fetchone()
    conn.close()
    return dict(habit) if habit else None

def get_all_habits():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM habits ORDER BY created_at')
    habits = cursor.fetchall()
    conn.close()
    return [dict(h) for h in habits]

def create_habit(name, color):
    conn = get_db()
    cursor = conn.cursor()
    created_at = datetime.now().strftime('%Y-%m-%d')
    cursor.execute(
        'INSERT INTO habits (name, color, created_at) VALUES (?, ?, ?)',
        (name, color, created_at)
    )
    habit_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return habit_id

def toggle_checkin(habit_id, date_str):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT * FROM checkins WHERE habit_id = ? AND date = ?',
        (habit_id, date_str)
    )
    checkin = cursor.fetchone()
    
    if checkin:
        cursor.execute(
            'DELETE FROM checkins WHERE habit_id = ? AND date = ?',
            (habit_id, date_str)
        )
        result = False
    else:
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute(
            'INSERT INTO checkins (habit_id, date, created_at) VALUES (?, ?, ?)',
            (habit_id, date_str, created_at)
        )
        result = True
    
    conn.commit()
    conn.close()
    return result

def get_checkins_for_date_range(habit_id, start_date, end_date):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''SELECT date FROM checkins 
           WHERE habit_id = ? AND date >= ? AND date <= ?
           ORDER BY date''',
        (habit_id, start_date, end_date)
    )
    checkins = cursor.fetchall()
    conn.close()
    return [c['date'] for c in checkins]

def is_checked(habit_id, date_str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT * FROM checkins WHERE habit_id = ? AND date = ?',
        (habit_id, date_str)
    )
    checkin = cursor.fetchone()
    conn.close()
    return checkin is not None

def get_all_tags():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tags ORDER BY name')
    tags = cursor.fetchall()
    conn.close()
    return [dict(t) for t in tags]

def get_tags_for_habit(habit_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT t.* FROM tags t
        JOIN habit_tags ht ON t.id = ht.tag_id
        WHERE ht.habit_id = ?
        ORDER BY t.name
    ''', (habit_id,))
    tags = cursor.fetchall()
    conn.close()
    return [dict(t) for t in tags]

def get_habits_by_tags(tag_ids=None):
    conn = get_db()
    cursor = conn.cursor()
    
    if tag_ids and len(tag_ids) > 0:
        placeholders = ','.join(['?' for _ in tag_ids])
        query = f'''
            SELECT DISTINCT h.* FROM habits h
            JOIN habit_tags ht ON h.id = ht.habit_id
            WHERE ht.tag_id IN ({placeholders})
            ORDER BY h.created_at
        '''
        cursor.execute(query, tag_ids)
    else:
        cursor.execute('SELECT * FROM habits ORDER BY created_at')
    
    habits = cursor.fetchall()
    conn.close()
    return [dict(h) for h in habits]

def create_habit(name, color, weekly_goal=5, tag_ids=None):
    conn = get_db()
    cursor = conn.cursor()
    created_at = datetime.now().strftime('%Y-%m-%d')
    cursor.execute(
        'INSERT INTO habits (name, color, created_at, weekly_goal) VALUES (?, ?, ?, ?)',
        (name, color, created_at, weekly_goal)
    )
    habit_id = cursor.lastrowid
    
    if tag_ids:
        for tag_id in tag_ids:
            try:
                cursor.execute(
                    'INSERT INTO habit_tags (habit_id, tag_id) VALUES (?, ?)',
                    (habit_id, tag_id)
                )
            except:
                pass
    
    conn.commit()
    conn.close()
    return habit_id

def update_habit(habit_id, name=None, color=None, weekly_goal=None, tag_ids=None):
    conn = get_db()
    cursor = conn.cursor()
    
    update_fields = []
    values = []
    
    if name is not None:
        update_fields.append('name = ?')
        values.append(name)
    if color is not None:
        update_fields.append('color = ?')
        values.append(color)
    if weekly_goal is not None:
        update_fields.append('weekly_goal = ?')
        values.append(weekly_goal)
    
    if update_fields:
        values.append(habit_id)
        cursor.execute(
            f'UPDATE habits SET {", ".join(update_fields)} WHERE id = ?',
            values
        )
    
    if tag_ids is not None:
        cursor.execute('DELETE FROM habit_tags WHERE habit_id = ?', (habit_id,))
        for tag_id in tag_ids:
            try:
                cursor.execute(
                    'INSERT INTO habit_tags (habit_id, tag_id) VALUES (?, ?)',
                    (habit_id, tag_id)
                )
            except:
                pass
    
    conn.commit()
    conn.close()
    return True

def get_week_start_end(today=None):
    if today is None:
        today = datetime.now()
    
    weekday = today.weekday()
    week_start = today - timedelta(days=weekday)
    week_end = week_start + timedelta(days=6)
    
    return week_start, week_end

def get_weekly_checkins(habit_id, week_start, week_end):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT date FROM checkins 
        WHERE habit_id = ? AND date >= ? AND date <= ?
        ORDER BY date
    ''', (
        habit_id,
        week_start.strftime('%Y-%m-%d'),
        week_end.strftime('%Y-%m-%d')
    ))
    checkins = cursor.fetchall()
    conn.close()
    return [c['date'] for c in checkins]

def get_past_weeks_data(habit_id, weeks_count=8):
    conn = get_db()
    cursor = conn.cursor()
    
    today = datetime.now()
    weekday = today.weekday()
    current_week_start = today - timedelta(days=weekday)
    
    weeks_data = []
    
    for i in range(weeks_count - 1, -1, -1):
        week_start = current_week_start - timedelta(weeks=i)
        week_end = week_start + timedelta(days=6)
        
        start_str = week_start.strftime('%Y-%m-%d')
        end_str = week_end.strftime('%Y-%m-%d')
        
        cursor.execute('''
            SELECT COUNT(*) as count FROM checkins 
            WHERE habit_id = ? AND date >= ? AND date <= ?
        ''', (habit_id, start_str, end_str))
        
        count = cursor.fetchone()['count']
        
        week_label = f'{week_start.month}/{week_start.day}-{week_end.month}/{week_end.day}'
        week_num = weeks_count - i
        
        weeks_data.append({
            'week_num': week_num,
            'week_label': week_label,
            'checkins_count': count,
            'week_start': start_str,
            'week_end': end_str
        })
    
    conn.close()
    return weeks_data

def migrate_existing_data():
    conn = get_db()
    cursor = conn.cursor()
    
    sample_tags = [
        ('学习', '#3498db'),
        ('健康', '#2ecc71'),
        ('工作', '#e74c3c'),
        ('生活', '#9b59b6')
    ]
    
    for name, color in sample_tags:
        cursor.execute(
            'INSERT OR IGNORE INTO tags (name, color) VALUES (?, ?)',
            (name, color)
        )
    
    cursor.execute('SELECT id, name FROM tags')
    tags = {row['name']: row['id'] for row in cursor.fetchall()}
    
    cursor.execute('SELECT id, name FROM habits')
    habits = cursor.fetchall()
    
    habit_tag_mapping = {
        '阅读': ['学习'],
        '运动': ['健康'],
        '早起': ['健康'],
        '冥想': ['健康'],
        '喝水': ['健康']
    }
    
    weekly_goal_mapping = {
        '阅读': 5,
        '运动': 4,
        '早起': 6,
        '冥想': 3,
        '喝水': 7
    }
    
    for habit in habits:
        habit_id = habit['id']
        habit_name = habit['name']
        
        if habit_name in habit_tag_mapping:
            tag_names = habit_tag_mapping[habit_name]
            for tag_name in tag_names:
                if tag_name in tags:
                    try:
                        cursor.execute(
                            'INSERT OR IGNORE INTO habit_tags (habit_id, tag_id) VALUES (?, ?)',
                            (habit_id, tags[tag_name])
                        )
                    except:
                        pass
        
        if habit_name in weekly_goal_mapping:
            cursor.execute(
                'UPDATE habits SET weekly_goal = ? WHERE id = ?',
                (weekly_goal_mapping[habit_name], habit_id)
            )
    
    conn.commit()
    conn.close()
