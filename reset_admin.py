from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    user = User.query.filter_by(username='admin').first()
    if user:
        user.password_hash = generate_password_hash('admin123')
        db.session.commit()
        print("Admin password reset to 'admin123'")
    else:
        # Create it if it doesn't exist (just in case)
        admin = User(username='admin', password_hash=generate_password_hash('admin123'), is_admin=True, frat_coins=1000000.0)
        db.session.add(admin)
        db.session.commit()
        print("Admin user created (admin/admin123)")
