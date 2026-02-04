from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    frat_coins = db.Column(db.Float, default=0.0)
    bets = db.relationship('Bet', backref='user', lazy=True)

class GameDay(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    betting_deadline = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    players = db.relationship('Player', backref='game_day', lazy=True)

class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    game_day_id = db.Column(db.Integer, db.ForeignKey('game_day.id'), nullable=False)
    description = db.Column(db.String(200)) # e.g. "Points Scored"
    baseline = db.Column(db.Float, nullable=False) # The Over/Under line, e.g. 20.5
    result_score = db.Column(db.Float, nullable=True) # Actual score, set by admin later
    
    # Simple dynamic odds tracking
    total_bet_over = db.Column(db.Float, default=0.0)
    total_bet_under = db.Column(db.Float, default=0.0)
    
    # Cached Odds (recalculated on bet)
    odds_over = db.Column(db.Float, default=1.90)
    odds_under = db.Column(db.Float, default=1.90)

class Bet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    choice = db.Column(db.String(10), nullable=False) # 'OVER' or 'UNDER'
    at_odds = db.Column(db.Float, nullable=False)
    potential_payout = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='PENDING')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    player = db.relationship('Player')
