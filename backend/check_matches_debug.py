
from app.core.database import SessionLocal
from app.models.match import Match, MatchStatus

db = SessionLocal()
matches = db.query(Match).all()

print(f"Total matches: {len(matches)}")
print("-" * 50)
print(f"{'ID':<5} | {'ExternalID':<12} | {'Status':<10} | {'Title'}")
print("-" * 50)

for m in matches[:20]:  # Show first 20
    print(f"{m.id:<5} | {str(m.external_id):<12} | {m.status.value:<10} | {m.title}")

print("-" * 50)
mock_count = db.query(Match).filter(Match.external_id == None).count()
print(f"Matches with None external_id: {mock_count}")
zero_ext_count = db.query(Match).filter(Match.external_id == 0).count()
print(f"Matches with 0 external_id: {zero_ext_count}")

live_count = db.query(Match).filter(Match.status == MatchStatus.LIVE).count()
scheduled_count = db.query(Match).filter(Match.status == MatchStatus.SCHEDULED).count()
print(f"Live matches: {live_count}")
print(f"Scheduled matches: {scheduled_count}")
