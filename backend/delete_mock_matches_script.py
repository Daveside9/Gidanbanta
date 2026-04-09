
from app.core.database import SessionLocal
from app.models.match import Match
from sqlalchemy import text

db = SessionLocal()

# Delete matches with no external_id
deleted_count = db.query(Match).filter(Match.external_id == None).delete()
print(f"Deleted {deleted_count} matches with NULL external ID.")

# Delete matches with 0 external_id
zero_count = db.query(Match).filter(Match.external_id == 0).delete()
print(f"Deleted {zero_count} matches with 0 external ID.")

# Also delete matches with specific mock names if they have external IDs (just in case)
mock_names = [
    "Liverpool vs Chelsea",
    "Toulouse vs Eintracht Frankfurt", 
    "Chelsea vs Atletico Madrid",
    "Toulouse vs Slavia Prague",
    "Ajax vs PAOK",
    "Bologna vs Fiorentina",
    "Fulham vs Bournemouth",
    "Athletic Bilbao vs Sevilla"
]
# Be careful not to delete real matches if they happen to have these names, but likely these are the mock ones.
# Providing they are mock, they probably don't have valid external_ids or were inserted manually.
# Let's check if they have valid external_ids > 0 before deleting.
for name in mock_names:
    matches = db.query(Match).filter(Match.title == name).all()
    for m in matches:
        # If external_id is low (manual?) or huge (random?), or if we just want to be safe.
        # But if we deleted NULL/0, maybe that's enough.
        # Let's just print them for now.
        print(f"Potential mock match remaining: {m.id} - {m.title} - ExtID: {m.external_id}")

db.commit()
print("Cleanup complete.")
