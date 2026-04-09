
import asyncio
import httpx
import sys
import os
from datetime import datetime, date, timedelta

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models.match import Match, MatchStatus, League, Team

async def fetch_week_matches():
    print("📺 Fetching Real Matches for Next 7 Days...")
    
    leagues = [
        ("eng.1", "Premier League"),
        ("esp.1", "La Liga"), 
        ("ger.1", "Bundesliga"),
        ("ita.1", "Serie A"),
        ("fra.1", "Ligue 1"),
        ("uefa.champions", "Champions League"),
        ("uefa.europa", "Europa League")
    ]
    
    all_matches = []
    
    async with httpx.AsyncClient() as client:
        for league_id, league_name in leagues:
            try:
                print(f"   Checking {league_name}...")
                # scoreboard usually returns a few days window, but let's see. 
                # often it just defaults to "current matchday" or "today".
                # querying with specific dates might be needed if defaults return nothing.
                # ESPN API supports dates? e.g. dates=YYYYMMDD
                
                # Let's try iterating dates 
                today = date.today()
                for i in range(7):
                    target_date = (today + timedelta(days=i)).strftime("%Y%m%d")
                    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league_id}/scoreboard?dates={target_date}"
                    
                    response = await client.get(url)
                    if response.status_code == 200:
                        data = response.json()
                        events = data.get("events", [])
                        
                        for event in events:
                             # Basic processing
                            home_team = event["competitions"][0]["competitors"][0]["team"]["displayName"]
                            away_team = event["competitions"][0]["competitors"][1]["team"]["displayName"]
                            
                            status_type = event.get("status", {}).get("type", {}).get("name", "")
                            match_date_str = event.get("date", "")
                            if not match_date_str: continue
                            
                            match_dt = datetime.fromisoformat(match_date_str.replace("Z", "+00:00"))
                            
                            our_status = MatchStatus.SCHEDULED
                            if "IN_PROGRESS" in status_type or "LIVE" in status_type:
                                our_status = MatchStatus.LIVE
                            elif "FINAL" in status_type:
                                our_status = MatchStatus.FINISHED
                                
                            all_matches.append({
                                "external_id": int(event["id"]),
                                "title": f"{home_team} vs {away_team}",
                                "home_team": home_team,
                                "away_team": away_team,
                                "home_score": int(event["competitions"][0]["competitors"][0]["score"]),
                                "away_score": int(event["competitions"][0]["competitors"][1]["score"]),
                                "status": our_status,
                                "scheduled_at": match_dt,
                                "league_name": league_name
                            })
                            
            except Exception as e:
                print(f"Error {league_name}: {e}")

    print(f"Found {len(all_matches)} matches.")
    
    if not all_matches:
        return

    # Save
    db = SessionLocal()
    for m in all_matches:
        # Upsert logic
        existing = db.query(Match).filter(Match.external_id == m["external_id"]).first()
        
        # Ensure League/Team exists (simplified, might skip if strictly following foreign keys)
        # The original script didn't seem to enforce foreign keys strictly or handled them.
        # Let's check if models require them.
        # Match model has home_team_id, away_team_id, league_id.
        # But my script just sets home_team string.
        # Wait, if I don't set IDs, will it fail?
        # The Match model definition:
        # home_team = Column(String, nullable=False)
        # home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
        # So it's NULLABLE. Good.
        
        if existing:
            existing.status = m["status"]
            existing.home_score = m["home_score"]
            existing.away_score = m["away_score"]
            existing.scheduled_at = m["scheduled_at"]
            
            # Find league ID (update it too)
            league_obj = db.query(League).filter(League.name == m["league_name"]).first()
            if not league_obj:
                    league_obj = db.query(League).filter(func.lower(League.name) == m["league_name"].lower()).first()
            
            if league_obj:
                existing.league_id = league_obj.id

        else:
            # Find league ID
            league_obj = db.query(League).filter(League.name == m["league_name"]).first()
            if not league_obj:
                    league_obj = db.query(League).filter(func.lower(League.name) == m["league_name"].lower()).first()
            
            league_id = league_obj.id if league_obj else None

            new_match = Match(
                external_id=m["external_id"],
                title=m["title"],
                home_team=m["home_team"],
                away_team=m["away_team"],
                home_score=m["home_score"],
                away_score=m["away_score"],
                status=m["status"],
                scheduled_at=m["scheduled_at"],
                league_id=league_id,
                is_featured=True,
                home_odds=1.9, away_odds=1.9, draw_odds=3.0
            ) 
            db.add(new_match)
    
    db.commit()
    print("Saved matches.")

if __name__ == "__main__":
    asyncio.run(fetch_week_matches())
