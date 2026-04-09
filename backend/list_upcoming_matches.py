
from app.core.database import SessionLocal
from app.models.match import Match
from datetime import datetime, timedelta

db = SessionLocal()
now = datetime.utcnow()
end = now + timedelta(days=7)

matches = db.query(Match).filter(
    Match.scheduled_at >= now,
    Match.scheduled_at <= end
).order_by(Match.scheduled_at).all()

print(f"--- Real Matches in DB (Next 7 Days) ---")
print(f"Total: {len(matches)}")
for m in matches:
    print(f"[{m.scheduled_at}] {m.title} (League: {m.league_id}) - Status: {m.status}")
