
from app.core.database import SessionLocal
from app.models.match import Match, League
from sqlalchemy import func

import logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

db = SessionLocal()


with open("data_quality_utf8.txt", "w", encoding="utf-8") as f:
    f.write("--- LEAGUES ---\n")
    leagues = db.query(League).all()
    league_map = {}
    for l in leagues:
        f.write(f"ID: {l.id} | Name: '{l.name}' (ExtID: {l.external_id})\n")
        league_map[l.id] = l.name

    f.write("\n--- MATCH SAMPLES BY LEAGUE ---\n")
    # Group by league_id and show a few matches for each
    league_ids = db.query(Match.league_id).distinct().all()
    for (lid,) in league_ids:
        lname = league_map.get(lid, "UNKNOWN")
        f.write(f"\nLeague ID: {lid} ({lname})\n")
        
        matches = db.query(Match).filter(Match.league_id == lid).limit(5).all()
        for m in matches:
            f.write(f"  - {m.title} (ExtID: {m.external_id})\n")

    f.write("\n--- MATCHES WITHOUT LEAGUE ---\n")
    no_league = db.query(Match).filter(Match.league_id == None).count()
    f.write(f"Count: {no_league}\n")

