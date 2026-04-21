from flask import Flask
from routes import main
from db import init_db, migrate_existing_data
import os

app = Flask(__name__)
app.register_blueprint(main)

def create_app():
    if not os.path.exists('habits.db'):
        init_db()
    else:
        init_db()
        migrate_existing_data()
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5001)
