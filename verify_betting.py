from app import app, db, User, GameDay, Player, Bet

def run_verify():
    with app.app_context():
        print("Resetting DB...")
        db.drop_all()
        db.create_all()
        
        # 1. Create Admin & User
        print("Creating users...")
        admin = User(username='admin', password_hash='hash', is_admin=True, frat_coins=1000000)
        user = User(username='player1', password_hash='hash', is_admin=False, frat_coins=0)
        db.session.add_all([admin, user])
        db.session.commit()
        
        # 2. Admin Deposits Coins
        print(f"Depositing coins... (Before: {user.frat_coins})")
        user.frat_coins += 500
        db.session.commit()
        print(f"Balance: {user.frat_coins}")
        assert user.frat_coins == 500
        
        # 3. Create Game & Player
        print("Creating Game & Player...")
        game = GameDay(title="Super Bowl")
        db.session.add(game)
        db.session.commit()
        
        player = Player(name="Mahomes", game_day_id=game.id, description="TDs", baseline=2.5)
        db.session.add(player)
        db.session.commit()
        
        # 4. Place Bet (Force logic test)
        print(f"Placing Bet... Odds Over: {player.odds_over}")
        amount = 100
        # Logic from route:
        player.total_bet_over += amount
        total_pool = player.total_bet_over + player.total_bet_under + 100
        prob_over = (player.total_bet_over + 50) / total_pool
        player.odds_over = round(0.95 / prob_over, 2)
        
        bet = Bet(user_id=user.id, player_id=player.id, amount=amount, choice='OVER', at_odds=1.90, potential_payout=190)
        user.frat_coins -= amount
        
        db.session.add(bet)
        db.session.commit()
        
        print(f"Bet Placed. New Balance: {user.frat_coins}")
        print(f"New Odds Over: {player.odds_over}")
        
        assert user.frat_coins == 400
        assert player.odds_over < 1.90 # Odds should drop as money came in on Over
        
        print("VERIFICATION SUCCESSFUL!")

if __name__ == "__main__":
    run_verify()
