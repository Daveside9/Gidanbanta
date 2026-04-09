
import asyncio
from app.core.database import SessionLocal
from app.api.v1.endpoints.matches import get_calendar_matches
from app.models.user import User
from app.models.match import Match
from fastapi import Request
from starlette.datastructures import URL
from datetime import datetime

# Mock objects
db = SessionLocal()
user = User(id=1, email="test@example.com", is_active=True)
request = Request(scope={"type": "http", "path": "/calendar/matches", "query_string": b""})

async def verify():
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"Testing for date: {today}")
    
    try:
        response = await get_calendar_matches(
            request=request,
            start_date=today,
            end_date=today,
            league_id=None,
            status=None,
            db=db,
            current_user=user
        )
        
        print(f"Total Matches Returned: {response.total}")
        for m in response.matches:
            print(f"[{m.id}] {m.home_team} vs {m.away_team} | Status: {m.status} | ExtID: {m.external_id}")
            
            if m.external_id is None or m.external_id == 0:
                print("❌ WARNING: MOCK MATCH DETECTED")
            
        # Check specific status filter interaction (Live)
        print("\nTesting Live Filter:")
        live_response = await get_calendar_matches(
            request=request,
            start_date=today,
            end_date=today,
            league_id=None,
            status="live",
            db=db,
            current_user=user
        )
        print(f"Live Matches: {live_response.total}")
        
        # Check specific league filter interaction
        print("\nTesting League Filter (ID=1 - Premier League?):")
        league_response = await get_calendar_matches(
            request=request,
            start_date=today,
            end_date=today,
            league_id=1,
            status=None,
            db=db,
            current_user=user
        )
        print(f"League 1 Matches: {league_response.total}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(verify())
