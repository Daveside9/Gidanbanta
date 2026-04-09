
from app.core.database import SessionLocal
from app.models.match import Match
from app.models.match import League

db = SessionLocal()

# Check matches and their league_ids
matches = db.query(Match).filter(Match.external_id != None).all()
print(f"Total Real Matches: {len(matches)}")

matches_without_league = 0
matches_with_league = 0

for m in matches:
    if m.league_id:
         matches_with_league += 1
         # Verify league exists
         l = db.query(League).filter(League.id == m.league_id).first()
         if not l:
             print(f"Match {m.id} has league_id {m.league_id} but league not found!")
    else:
        matches_without_league += 1
        print(f"Match {m.id} '{m.title}' has NO league_id")

print(f"Matches with League: {matches_with_league}")
print(f"Matches WITHOUT League: {matches_without_league}")

# List available leagues
leagues = db.query(League).all()
print(f"Total Leagues: {len(leagues)}")
for l in leagues:
    print(f"ID: {l.id} | Name: {l.name} | ExtID: {l.external_id}")
