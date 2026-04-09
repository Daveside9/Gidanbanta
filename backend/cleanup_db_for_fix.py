
from app.core.database import SessionLocal
from app.models.match import Match, League
import logging

logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

db = SessionLocal()

print("--- STARTING CLEANUP ---")

# 1. Delete ALL matches (Fresh Start)
print("Deleting all matches...")
db.query(Match).delete()
db.commit()
print("All matches deleted.")

# 2. Fix League Duplicates
# We want to keep standard IDs.
# Bad IDs identified: 3 (Serie A), 6 (Bundesliga), 7 (Ligue 1)
# Checking names to be sure.

bad_ids = [3, 6, 7]
print(f"Deleting duplicate leagues: {bad_ids}")
db.query(League).filter(League.id.in_(bad_ids)).delete(synchronize_session=False)
db.commit()

# Verify Remaining Leagues
print("\n--- REMAINING LEAGUES ---")
leagues = db.query(League).all()
for l in leagues:
    print(f"ID: {l.id} | Name: {l.name}")

print("\nCleanup Complete. Ready to re-fetch.")
