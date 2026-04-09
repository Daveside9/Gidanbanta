
import requests
import sys
import os
from datetime import datetime, date, timedelta
import traceback
import time

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.core.config import settings
from app.models.match import Match, MatchStatus

# ESPN League ID -> Internal DB ID
# EPL=eng.1 -> 1
# La Liga=esp.1 -> 2
# UCL=uefa.champions -> 4
# Serie A=ita.1 -> 8
# Bundesliga=ger.1 -> 9
# Ligue 1=fra.1 -> 10
LEAGUE_CONFIG = [
    ("eng.1", 1),
    ("esp.1", 2),
    ("uefa.champions", 4),
    ("ita.1", 8),
    ("ger.1", 9),
    ("fra.1", 10),
]

def fetch_matches():
    print("⚽ Starting Real-Time Fetch from ESPN (Fallback)...")
    
    db = SessionLocal()
    total_found = 0

    # Fetch 7 days
    dates_to_check = [(date.today() + timedelta(days=i)).strftime("%Y%m%d") for i in range(8)]
    
    for league_code, internal_id in LEAGUE_CONFIG:
        print(f"   Checking League: {league_code} (Internal ID: {internal_id})...")
        
        for date_str in dates_to_check:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league_code}/scoreboard?dates={date_str}"
            
            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                events = data.get("events", [])
                
                for event in events:
                    # Parse Event
                    comp = event["competitions"][0]
                    home_team = comp["competitors"][0]["team"]["displayName"]
                    away_team = comp["competitors"][1]["team"]["displayName"]
                    home_score = int(comp["competitors"][0]["score"])
                    away_score = int(comp["competitors"][1]["score"])
                    
                    status_type = event["status"]["type"]["name"] # STATUS_FINAL, STATUS_SCHEDULED, STATUS_IN_PROGRESS
                    
                    our_status = MatchStatus.SCHEDULED
                    if "IN_PROGRESS" in status_type or "HALFTIME" in status_type:
                        our_status = MatchStatus.LIVE
                    elif "FINAL" in status_type:
                        our_status = MatchStatus.FINISHED
                    elif "POSTPONED" in status_type:
                        our_status = MatchStatus.POSTPONED
                    
                    match_dt = datetime.fromisoformat(event["date"].replace("Z", "+00:00"))
                    external_id = int(event["id"])

                    # Upsert
                    existing = db.query(Match).filter(Match.external_id == external_id).first()
                    
                    if existing:
                        existing.status = our_status
                        existing.home_score = home_score
                        existing.away_score = away_score
                        existing.scheduled_at = match_dt
                        existing.league_id = internal_id # Enforce!
                    else:
                        new_match = Match(
                            external_id=external_id,
                            title=f"{home_team} vs {away_team}",
                            home_team=home_team,
                            away_team=away_team,
                            home_score=home_score,
                            away_score=away_score,
                            status=our_status,
                            scheduled_at=match_dt,
                            league_id=internal_id, 
                            is_featured=True,
                            stream_url="https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
                            home_odds=1.5, away_odds=2.5, draw_odds=3.0
                        )
                        db.add(new_match)
                    
                    total_found += 1

                db.commit() # Commit per league/date to save progress
                
            except Exception as e:
                print(f"Error fetching {league_code} on {date_str}: {e}")
    
    print(f"✅ Finished. Processed {total_found} matches.")

if __name__ == "__main__":
    fetch_matches()
