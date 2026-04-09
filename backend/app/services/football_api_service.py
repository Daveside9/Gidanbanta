"""
Football API Service
Fetches real-time match data from external APIs
"""
import httpx
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.match import Match, MatchStatus, Team, League
from app.models.user import User

logger = logging.getLogger(__name__)

class FootballAPIService:
    """Service for fetching real-time football data"""
    
    def __init__(self):
        self.football_data_token = settings.FOOTBALL_DATA_TOKEN
        self.football_data_base_url = "https://api.football-data.org/v4"
        
    async def fetch_live_matches(self, db: Session) -> List[Dict[str, Any]]:
        """
        Fetch live matches from Football-Data.org API
        """
        if not self.football_data_token:
            logger.warning("No Football Data API token configured")
            return []
            
        try:
            headers = {
                "X-Auth-Token": self.football_data_token
            }
            
            # Get today's matches
            today = datetime.now().strftime("%Y-%m-%d")
            tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            
            async with httpx.AsyncClient() as client:
                # Fetch matches for today and tomorrow
                response = await client.get(
                    f"{self.football_data_base_url}/matches",
                    headers=headers,
                    params={
                        "dateFrom": today,
                        "dateTo": tomorrow,
                        "status": "LIVE,SCHEDULED,FINISHED"
                    },
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    matches = data.get("matches", [])
                    
                    # Transform API data to our format
                    transformed_matches = []
                    for match in matches:
                        transformed_match = self._transform_match_data(match)
                        if transformed_match:
                            transformed_matches.append(transformed_match)
                    
                    logger.info(f"Fetched {len(transformed_matches)} matches from Football-Data API")
                    return transformed_matches
                    
                else:
                    logger.error(f"Football-Data API error: {response.status_code} - {response.text}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error fetching live matches: {e}")
            return []
    
    def _transform_match_data(self, api_match: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Transform API match data to our internal format"""
        try:
            # Extract match info
            match_id = api_match.get("id")
            if not match_id:
                return None
                
            home_team = api_match.get("homeTeam", {})
            away_team = api_match.get("awayTeam", {})
            competition = api_match.get("competition", {})
            
            # Map API status to our status
            api_status = api_match.get("status")
            status_mapping = {
                "SCHEDULED": MatchStatus.SCHEDULED,
                "TIMED": MatchStatus.SCHEDULED,
                "IN_PLAY": MatchStatus.LIVE,
                "PAUSED": MatchStatus.LIVE,
                "FINISHED": MatchStatus.FINISHED,
                "POSTPONED": MatchStatus.POSTPONED,
                "CANCELLED": MatchStatus.CANCELLED,
                "SUSPENDED": MatchStatus.SUSPENDED
            }
            
            match_status = status_mapping.get(api_status, MatchStatus.SCHEDULED)
            
            # Extract scores
            score = api_match.get("score", {})
            fulltime_score = score.get("fullTime", {})
            home_score = fulltime_score.get("home")
            away_score = fulltime_score.get("away")
            
            # Parse scheduled time
            utc_date = api_match.get("utcDate")
            if utc_date:
                scheduled_at = datetime.fromisoformat(utc_date.replace("Z", "+00:00"))
            else:
                scheduled_at = datetime.utcnow()
            
            return {
                "external_id": match_id,
                "title": f"{home_team.get('name', 'Unknown')} vs {away_team.get('name', 'Unknown')}",
                "home_team": home_team.get("name", "Unknown"),
                "away_team": away_team.get("name", "Unknown"),
                "home_team_id": home_team.get("id"),
                "away_team_id": away_team.get("id"),
                "league_name": competition.get("name", "Unknown League"),
                "league_id": competition.get("id"),
                "home_score": home_score,
                "away_score": away_score,
                "status": match_status,
                "scheduled_at": scheduled_at,
                "is_featured": match_status == MatchStatus.LIVE,  # Feature live matches
                "home_odds": 1.85,  # Default odds (would need betting API for real odds)
                "away_odds": 2.10,
                "draw_odds": 3.20
            }
            
        except Exception as e:
            logger.error(f"Error transforming match data: {e}")
            return None
    
    async def update_matches_in_db(self, db: Session) -> int:
        """
        Fetch live matches and update database
        Returns number of matches updated
        """
        try:
            # Fetch live matches from API
            api_matches = await self.fetch_live_matches(db)
            
            if not api_matches:
                return 0
            
            updated_count = 0
            
            for match_data in api_matches:
                external_id = match_data.get("external_id")
                if not external_id:
                    continue
                
                # Check if match exists
                existing_match = db.query(Match).filter(
                    Match.external_id == external_id
                ).first()
                
                if existing_match:
                    # Update existing match
                    existing_match.status = match_data["status"]
                    existing_match.home_score = match_data["home_score"]
                    existing_match.away_score = match_data["away_score"]
                    existing_match.is_featured = match_data["is_featured"]
                    existing_match.last_synced = datetime.utcnow()
                    
                    # Update started/ended times based on status
                    if match_data["status"] == MatchStatus.LIVE and not existing_match.started_at:
                        existing_match.started_at = datetime.utcnow()
                    elif match_data["status"] == MatchStatus.FINISHED and not existing_match.ended_at:
                        existing_match.ended_at = datetime.utcnow()
                    
                    updated_count += 1
                    
                else:
                    # Create new match
                    new_match = Match(
                        external_id=external_id,
                        title=match_data["title"],
                        home_team=match_data["home_team"],
                        away_team=match_data["away_team"],
                        home_score=match_data["home_score"],
                        away_score=match_data["away_score"],
                        status=match_data["status"],
                        scheduled_at=match_data["scheduled_at"],
                        is_featured=match_data["is_featured"],
                        home_odds=match_data["home_odds"],
                        away_odds=match_data["away_odds"],
                        draw_odds=match_data["draw_odds"],
                        last_synced=datetime.utcnow(),
                        created_at=datetime.utcnow()
                    )
                    
                    # Set started/ended times based on status
                    if match_data["status"] == MatchStatus.LIVE:
                        new_match.started_at = datetime.utcnow()
                    elif match_data["status"] == MatchStatus.FINISHED:
                        new_match.ended_at = datetime.utcnow()
                    
                    db.add(new_match)
                    updated_count += 1
            
            # Commit all changes
            db.commit()
            
            logger.info(f"Updated {updated_count} matches in database")
            return updated_count
            
        except Exception as e:
            logger.error(f"Error updating matches in database: {e}")
            db.rollback()
            return 0

# Global service instance
football_api_service = FootballAPIService()