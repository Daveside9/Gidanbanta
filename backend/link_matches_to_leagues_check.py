
from app.core.database import SessionLocal
from app.models.match import Match, League
from sqlalchemy import func

db = SessionLocal()

# Matches without league_id
matches = db.query(Match).filter(Match.league_id == None).all()
print(f"Processing {len(matches)} matches without league...")

# Get leagues map
leagues = db.query(League).all()
league_map = {l.name.lower(): l.id for l in leagues}

updated_count = 0

# Mapping logic
# The `fetch_week_matches.py` script didn't save the league name in the DB! 
# It only used it for print.
# But `fetch_week_matches.py` knows the league when iterating.
# Wait, the `fetch_and_save_real_matches.py` saved `match_data['league_name']`? No, the model `Match` doesn't have `league_name` column.
# It has `league_id`.
# The previous fetch script failed to set `league_id`.

# I need to re-fetch or deduce league from team names? Deduce is hard.
# Better to re-run a fetch script that properly sets league_id.

# Let's modify `fetch_week_matches.py` to set league_id.

print("This script is just a check. Matches need re-fetching with correct league association.")
