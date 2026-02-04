from flask import Flask, render_template, redirect, url_for, request, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, GameDay, Player, Bet
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'frat-coin-secret-key-change-me' # TODO: Use env var for prod
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fratcoin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('login.html') # Default to login for landing if not auth

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
        else:
            new_user = User(username=username, password_hash=generate_password_hash(password))
            db.session.add(new_user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
            
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Show active games
    games = GameDay.query.filter_by(is_active=True).all()
    # Show user's recent bets
    my_bets = Bet.query.filter_by(user_id=current_user.id).order_by(Bet.timestamp.desc()).limit(10).all()
    
    # Activity Feed (Global)
    recent_activity = Bet.query.order_by(Bet.timestamp.desc()).limit(10).all()

    return render_template('dashboard.html', games=games, my_bets=my_bets, recent_activity=recent_activity)

@app.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    users = User.query.all()
    games = GameDay.query.order_by(GameDay.date.desc()).all()
    return render_template('admin.html', users=users, games=games)

@app.route('/leaderboard')
@login_required
def leaderboard():
    # Top 20 users by Frat Coin balance
    users = User.query.order_by(User.frat_coins.desc()).limit(20).all()
    return render_template('leaderboard.html', users=users)

@app.route('/admin/deposit', methods=['POST'])
@login_required
def admin_deposit():
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    user_id = request.form.get('user_id')
    amount = float(request.form.get('amount'))
    user = User.query.get(user_id)
    if user:
        user.frat_coins += amount
        db.session.commit()
        flash(f'Added {amount} FC to {user.username}', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    if user_id == current_user.id:
        flash('You cannot delete yourself.', 'error')
        return redirect(url_for('admin_panel'))
        
    user = User.query.get_or_404(user_id)
    # Delete related bets first
    Bet.query.filter_by(user_id=user.id).delete()
    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.username} deleted.', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/reset_password/<int:user_id>', methods=['POST'])
@login_required
def admin_reset_password(user_id):
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    new_pass = request.form.get('new_password')
    
    if new_pass:
        user.password_hash = generate_password_hash(new_pass)
        db.session.commit()
        flash(f'Password for {user.username} reset successfully.', 'success')
    else:
        flash('Password cannot be empty.', 'error')
        
    return redirect(url_for('admin_panel'))



@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_pw = request.form.get('current_password')
        new_pw = request.form.get('new_password')
        
        if check_password_hash(current_user.password_hash, current_pw):
            current_user.password_hash = generate_password_hash(new_pw)
            db.session.commit()
            flash('Password updated successfully!', 'success')
        else:
            flash('Incorrect current password.', 'error')
            
    return render_template('profile.html')

@app.route('/admin/create_game', methods=['POST'])
@login_required
def admin_create_game():
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    title = request.form.get('title')
    deadline_str = request.form.get('deadline')
    
    betting_deadline = None
    if deadline_str:
        try:
            betting_deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('Invalid date format.', 'error')
            return redirect(url_for('admin_panel'))

    new_game = GameDay(title=title, betting_deadline=betting_deadline)
    db.session.add(new_game)
    db.session.commit()
    flash(f'Game Day "{title}" created!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/add_player', methods=['POST'])
@login_required
def admin_add_player():
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    game_day_id = request.form.get('game_day_id')
    name = request.form.get('name')
    description = request.form.get('description')
    baseline = float(request.form.get('baseline'))
    
    new_player = Player(name=name, game_day_id=game_day_id, description=description, baseline=baseline)
    db.session.add(new_player)
    db.session.commit()
    flash(f'{name} added to roster!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/settle_bet/<int:player_id>', methods=['POST'])
@login_required
def settle_bet(player_id):
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    
    player = Player.query.get_or_404(player_id)
    try:
        actual_score = float(request.form.get('actual_score'))
    except (TypeError, ValueError):
        flash('Invalid score.', 'error')
        return redirect(url_for('admin_panel'))
        
    player.result_score = actual_score
    
    # Process Bets
    bets = Bet.query.filter_by(player_id=player.id, status='PENDING').all()
    count_settled = 0
    
    for bet in bets:
        won = False
        if bet.choice == 'OVER' and actual_score > player.baseline:
            won = True
        elif bet.choice == 'UNDER' and actual_score < player.baseline:
            won = True
        
        # Determine Status
        if won:
            bet.status = 'WON'
            bet.user.frat_coins += bet.potential_payout
        elif actual_score == player.baseline: # Push
             bet.status = 'VOID'
             bet.user.frat_coins += bet.amount # Refund
        else:
            bet.status = 'LOST'
            
        count_settled += 1
        
    db.session.commit()
    flash(f'Settled {count_settled} bets for {player.name}. Result: {actual_score}', 'success')
    return redirect(url_for('admin_panel'))
@app.route('/bet/<int:player_id>', methods=['POST'])
@login_required
def place_bet(player_id):
    player = Player.query.get_or_404(player_id)
    
    # Check Deadline
    if player.game_day.betting_deadline and datetime.utcnow() > player.game_day.betting_deadline:
        flash('Betting for this game has closed.', 'error')
        return redirect(url_for('dashboard'))
    amount = float(request.form.get('amount'))
    choice = request.form.get('choice') # OVER or UNDER
    
    if amount > current_user.frat_coins:
        flash('Insufficient funds!', 'error')
        return redirect(url_for('dashboard'))
    
    if amount <= 0:
        flash('Invalid amount.', 'error')
        return redirect(url_for('dashboard'))

    # Calculate Odds (Simplified Dynamic Spread)
    odds = player.odds_over if choice == 'OVER' else player.odds_under
    
    # Update Player Pools
    if choice == 'OVER':
        player.total_bet_over += amount
    else:
        player.total_bet_under += amount
        
    # Recalculate Odds: Balance pools with House Edge
    total_pool = player.total_bet_over + player.total_bet_under + 100 
    
    prob_over = (player.total_bet_over + 50) / total_pool
    player.odds_over = round(0.95 / prob_over, 2)
    player.odds_under = round(0.95 / (1 - prob_over), 2)
    
    # Bound odds
    player.odds_over = max(1.05, min(10.0, player.odds_over))
    player.odds_under = max(1.05, min(10.0, player.odds_under))

    # Create Bet
    potential_payout = amount * odds
    bet = Bet(user_id=current_user.id, player_id=player.id, amount=amount, choice=choice, at_odds=odds, potential_payout=potential_payout)
    
    # Deduct Balance
    current_user.frat_coins -= amount
    
    db.session.add(bet)
    db.session.commit()
    
    flash(f'Bet placed on {player.name} {choice}! Potential Win: {potential_payout}', 'success')
    return redirect(url_for('dashboard'))

# --- Init DB ---
with app.app_context():
    db.create_all()
    # Create a default admin if none exists
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password_hash=generate_password_hash('admin123'), is_admin=True, frat_coins=1000000.0)
        db.session.add(admin)
        db.session.commit()
        print("Admin user created (admin/admin123)")

@app.route('/admin/reset_data', methods=['POST'])
@login_required
def admin_reset_data():
    if not current_user.is_admin: return redirect(url_for('dashboard'))
    
    try:
        # Delete all game data
        db.session.query(Bet).delete()
        db.session.query(Player).delete()
        db.session.query(GameDay).delete()
        
        # Reset all user balances to 1000 (stimulus check!)
        users = User.query.all()
        for user in users:
            user.frat_coins = 1000.0
            
        db.session.commit()
        flash('SYSTEM RESET SUCCESSFUL. Welcome to the new age.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Reset failed: {e}', 'error')
        
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    app.run(debug=True)
