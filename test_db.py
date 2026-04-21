from db import init_db, migrate_existing_data
import os

if os.path.exists('habits.db'):
    print("Existing database found. Migrating...")
    init_db()
    migrate_existing_data()
    print("Migration completed.")
else:
    print("No existing database. Creating new one...")
    init_db()
    print("Database created.")

from db import get_all_habits, get_all_tags, get_tags_for_habit

print("\n=== Habits ===")
habits = get_all_habits()
for h in habits:
    print(f"  - {h['name']} (color: {h['color']}, weekly_goal: {h.get('weekly_goal', 'N/A')})")
    tags = get_tags_for_habit(h['id'])
    if tags:
        print(f"    Tags: {[t['name'] for t in tags]}")

print("\n=== Tags ===")
tags = get_all_tags()
for t in tags:
    print(f"  - {t['name']} (color: {t['color']})")
