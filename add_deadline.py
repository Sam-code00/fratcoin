from app import app, db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE game_day ADD COLUMN betting_deadline DATETIME"))
            conn.commit()
        print("Successfully added betting_deadline column.")
    except Exception as e:
        print(f"Error (column might already exist): {e}")
