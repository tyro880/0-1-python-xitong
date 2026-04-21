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
            created_at TEXT NOT NULL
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
    
    cursor.execute('SELECT COUNT(*) as count FROM habits')
    count = cursor.fetchone()['count']
    
    if count == 0:
        seed_data(cursor)
    
    conn.commit()
    conn.close()

def seed_data(cursor):
    today = datetime.now()
    
    sample_habits = [
        ('阅读', '#2ecc71'),
        ('运动', '#3498db'),
        ('早起', '#e74c3c'),
        ('冥想', '#9b59b6'),
        ('喝水', '#f39c12')
    ]
    
    for name, color in sample_habits:
        created_at = (today - timedelta(days=365)).strftime('%Y-%m-%d')
        cursor.execute(
            'INSERT INTO habits (name, color, created_at) VALUES (?, ?, ?)',
            (name, color, created_at)
        )
        habit_id = cursor.lastrowid
        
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
