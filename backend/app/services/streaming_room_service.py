"""
Streaming Room Service
Manages room capacity, user assignments, and room creation
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.match import Match, StreamingRoom, StreamingRoomSession
from app.models.user import User, UserRole
from datetime import datetime

logger = logging.getLogger(__name__)

class StreamingRoomService:
    """Service for managing streaming room capacity and assignments"""
    
    MAX_ROOM_CAPACITY = 50
    
    def __init__(self):
        pass
    
    def get_or_create_rooms_for_match(self, db: Session, match_id: int) -> List[StreamingRoom]:
        """
        Get existing rooms for a match or create the first room
        """
        try:
            # Get existing rooms for this match
            existing_rooms = db.query(StreamingRoom).filter(
                StreamingRoom.match_id == match_id,
                StreamingRoom.is_active == True
            ).order_by(StreamingRoom.room_number).all()
            
            if existing_rooms:
                return existing_rooms
            
            # Create first room if none exist
            match = db.query(Match).filter(Match.id == match_id).first()
            if not match:
                raise ValueError(f"Match {match_id} not found")
            
            first_room = StreamingRoom(
                match_id=match_id,
                room_number=1,
                name=f"{match.title} - Room 1",
                max_capacity=self.MAX_ROOM_CAPACITY,
                current_users=0,
                is_full=False,
                is_active=True
            )
            
            db.add(first_room)
            db.commit()
            db.refresh(first_room)
            
            logger.info(f"Created first room for match {match_id}: {first_room.name}")
            return [first_room]
            
        except Exception as e:
            logger.error(f"Error getting/creating rooms for match {match_id}: {e}")
            db.rollback()
            return []
    
    def find_available_room(self, db: Session, match_id: int, user: User) -> Optional[StreamingRoom]:
        """
        Find an available room for a user
        Admins can join any room regardless of capacity
        """
        try:
            # Get all active rooms for this match
            rooms = db.query(StreamingRoom).filter(
                StreamingRoom.match_id == match_id,
                StreamingRoom.is_active == True
            ).order_by(StreamingRoom.room_number).all()
            
            # If no rooms exist, create the first one
            if not rooms:
                rooms = self.get_or_create_rooms_for_match(db, match_id)
            
            # Admins can join any room
            if user.role == UserRole.ADMIN:
                return rooms[0] if rooms else None
            
            # For regular users, find a room with space
            for room in rooms:
                if room.current_users < room.max_capacity:
                    return room
            
            # All rooms are full, create a new one
            return self.create_new_room(db, match_id, len(rooms) + 1)
            
        except Exception as e:
            logger.error(f"Error finding available room for match {match_id}: {e}")
            return None
    
    def create_new_room(self, db: Session, match_id: int, room_number: int) -> Optional[StreamingRoom]:
        """
        Create a new room when all existing rooms are full
        """
        try:
            match = db.query(Match).filter(Match.id == match_id).first()
            if not match:
                return None
            
            new_room = StreamingRoom(
                match_id=match_id,
                room_number=room_number,
                name=f"{match.title} - Room {room_number}",
                max_capacity=self.MAX_ROOM_CAPACITY,
                current_users=0,
                is_full=False,
                is_active=True
            )
            
            db.add(new_room)
            db.commit()
            db.refresh(new_room)
            
            logger.info(f"Created new room {room_number} for match {match_id}: {new_room.name}")
            return new_room
            
        except Exception as e:
            logger.error(f"Error creating new room for match {match_id}: {e}")
            db.rollback()
            return None
    
    def join_room(self, db: Session, room_id: int, user: User, socket_id: str = None) -> Tuple[bool, str, Optional[StreamingRoomSession]]:
        """
        Join a user to a streaming room
        Returns (success, message, session)
        """
        try:
            # Get the room
            room = db.query(StreamingRoom).filter(StreamingRoom.id == room_id).first()
            if not room:
                return False, "Room not found", None
            
            # Check if user is already in this room
            existing_session = db.query(StreamingRoomSession).filter(
                StreamingRoomSession.room_id == room_id,
                StreamingRoomSession.user_id == user.id,
                StreamingRoomSession.is_active == True
            ).first()
            
            if existing_session:
                # Update existing session
                existing_session.last_active = datetime.utcnow()
                existing_session.socket_id = socket_id
                db.commit()
                return True, f"Rejoined {room.name}", existing_session
            
            # Check room capacity (admins bypass this check)
            if user.role != UserRole.ADMIN and room.current_users >= room.max_capacity:
                return False, f"Room {room.name} is full ({room.current_users}/{room.max_capacity})", None
            
            # Create new session
            session = StreamingRoomSession(
                room_id=room_id,
                user_id=user.id,
                socket_id=socket_id,
                is_active=True
            )
            
            db.add(session)
            
            # Update room user count (don't count admins towards capacity)
            if user.role != UserRole.ADMIN:
                room.current_users += 1
                room.is_full = room.current_users >= room.max_capacity
            
            db.commit()
            db.refresh(session)
            
            logger.info(f"User {user.id} joined room {room.name} ({room.current_users}/{room.max_capacity})")
            return True, f"Joined {room.name}", session
            
        except Exception as e:
            logger.error(f"Error joining room {room_id} for user {user.id}: {e}")
            db.rollback()
            return False, f"Failed to join room: {str(e)}", None
    
    def leave_room(self, db: Session, room_id: int, user_id: int) -> Tuple[bool, str]:
        """
        Remove a user from a streaming room
        """
        try:
            # Find active session
            session = db.query(StreamingRoomSession).filter(
                StreamingRoomSession.room_id == room_id,
                StreamingRoomSession.user_id == user_id,
                StreamingRoomSession.is_active == True
            ).first()
            
            if not session:
                return True, "User not in room"
            
            # Get user and room info
            user = db.query(User).filter(User.id == user_id).first()
            room = db.query(StreamingRoom).filter(StreamingRoom.id == room_id).first()
            
            # Deactivate session
            session.is_active = False
            session.left_at = datetime.utcnow()
            
            # Update room user count (don't count admins)
            if user and user.role != UserRole.ADMIN and room:
                room.current_users = max(0, room.current_users - 1)
                room.is_full = room.current_users >= room.max_capacity
            
            db.commit()
            
            logger.info(f"User {user_id} left room {room.name if room else room_id}")
            return True, "Left room successfully"
            
        except Exception as e:
            logger.error(f"Error leaving room {room_id} for user {user_id}: {e}")
            db.rollback()
            return False, f"Failed to leave room: {str(e)}"
    
    def get_room_info(self, db: Session, match_id: int) -> List[Dict[str, Any]]:
        """
        Get information about all rooms for a match
        """
        try:
            rooms = db.query(StreamingRoom).filter(
                StreamingRoom.match_id == match_id,
                StreamingRoom.is_active == True
            ).order_by(StreamingRoom.room_number).all()
            
            room_info = []
            for room in rooms:
                room_info.append({
                    "id": room.id,
                    "room_number": room.room_number,
                    "name": room.name,
                    "current_users": room.current_users,
                    "max_capacity": room.max_capacity,
                    "is_full": room.is_full,
                    "availability": "Full" if room.is_full else f"{room.max_capacity - room.current_users} spots left"
                })
            
            return room_info
            
        except Exception as e:
            logger.error(f"Error getting room info for match {match_id}: {e}")
            return []
    
    def get_user_room(self, db: Session, match_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Get the room a user is currently in for a specific match
        """
        try:
            session = db.query(StreamingRoomSession).join(StreamingRoom).filter(
                StreamingRoom.match_id == match_id,
                StreamingRoomSession.user_id == user_id,
                StreamingRoomSession.is_active == True
            ).first()
            
            if session and session.room:
                return {
                    "room_id": session.room.id,
                    "room_number": session.room.room_number,
                    "room_name": session.room.name,
                    "current_users": session.room.current_users,
                    "max_capacity": session.room.max_capacity,
                    "joined_at": session.joined_at
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting user room for match {match_id}, user {user_id}: {e}")
            return None
    
    def cleanup_inactive_sessions(self, db: Session, inactive_minutes: int = 30):
        """
        Clean up sessions that have been inactive for too long
        """
        try:
            cutoff_time = datetime.utcnow() - timedelta(minutes=inactive_minutes)
            
            # Find inactive sessions
            inactive_sessions = db.query(StreamingRoomSession).filter(
                StreamingRoomSession.is_active == True,
                StreamingRoomSession.last_active < cutoff_time
            ).all()
            
            cleaned_count = 0
            for session in inactive_sessions:
                # Leave the room
                success, _ = self.leave_room(db, session.room_id, session.user_id)
                if success:
                    cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} inactive sessions")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up inactive sessions: {e}")
            return 0

# Global service instance
streaming_room_service = StreamingRoomService()