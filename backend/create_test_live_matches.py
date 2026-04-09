"""
Create test live matches for demonstration
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from app.models.match import Match, MatchStatus
from app.core.config import settings

# Create engine and session
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_test_live_matches():
    """Create some test live matches"""
    db = SessionLocal()
    
    try:
        # Create test live matches
        live_matches = [
            {
                "external_id": 1001,
                "title": "Manchester United vs Liverpool",
                "home_team": "Manchester United",
                "away_team": "Liverpool",
                "home_score": 1,
                "away_score": 2,
                "status": MatchStatus.LIVE,
                "scheduled_at": datetime.utcnow() - timedelta(minutes=45),
                "started_at": datetime.utcnow() - timedelta(minutes=45),
                "is_featured": True,
                "home_odds": 2.10,
                "away_odds": 1.85,
                "draw_odds": 3.40
            },
            {
                "external_id": 1002,
                "title": "Chelsea vs Arsenal",
                "home_team": "Chelsea",
                "away_team": "Arsenal",
                "home_score": 0,
                "away_score": 1,
                "status": MatchStatus.LIVE,
                "scheduled_at": datetime.utcnow() - timedelta(minutes=30),
                "started_at": datetime.utcnow() - timedelta(minutes=30),
                "is_featured": True,
                "home_odds": 1.95,
                "away_odds": 2.05,
                "draw_odds": 3.20
            },
            {
                "external_id": 1003,
                "title": "Real Madrid vs Barcelona",
                "home_team": "Real Madrid",
                "away_team": "Barcelona",
                "home_score": 2,
                "away_score": 2,
                "status": MatchStatus.LIVE,
                "scheduled_at": datetime.utcnow() - timedelta(minutes=60),
                "started_at": datetime.utcnow() - timedelta(minutes=60),
                "is_featured": True,
                "home_odds": 2.20,
                "away_odds": 1.90,
                "draw_odds": 3.10
            }
        ]
        
        for match_data in live_matches:
            # Check if match already exists
            existing = db.query(Match).filter(Match.external_id == match_data["external_id"]).first()
            
            if not existing:
                match = Match(**match_data)
                match.created_at = datetime.utcnow()
                match.last_synced = datetime.utcnow()
                db.add(match)
                print(f"Created live match: {match_data['title']}")
            else:
                # Update existing match
                for key, value in match_data.items():
                    setattr(existing, key, value)
                existing.last_synced = datetime.utcnow()
                print(f"Updated live match: {match_data['title']}")
        
        db.commit()
        print(f"Successfully created/updated {len(live_matches)} live matches")
        
    except Exception as e:
        print(f"Error creating test matches: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_test_live_matches()