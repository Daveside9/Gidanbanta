"""
Streaming Room Endpoints
Manage streaming room capacity and user assignments
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.match import Match, StreamingRoom
from app.services.streaming_room_service import streaming_room_service

router = APIRouter()

class RoomJoinRequest(BaseModel):
    socket_id: str = None

class RoomInfo(BaseModel):
    id: int
    room_number: int
    name: str
    current_users: int
    max_capacity: int
    is_full: bool
    availability: str

class RoomJoinResponse(BaseModel):
    success: bool
    message: str
    room_info: Dict[str, Any] = None
    available_rooms: List[RoomInfo] = []

@router.get("/match/{match_id}/rooms", response_model=List[RoomInfo])
async def get_match_rooms(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all available rooms for a match
    """
    # Check if match exists
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )
    
    # Get room information
    rooms_info = streaming_room_service.get_room_info(db, match_id)
    
    return [RoomInfo(**room) for room in rooms_info]

@router.post("/match/{match_id}/join", response_model=RoomJoinResponse)
async def join_streaming_room(
    match_id: int,
    request: RoomJoinRequest = RoomJoinRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Join a streaming room for a match
    Automatically assigns user to available room or creates new one if needed
    """
    # Check if match exists
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )
    
    # Check if user is already in a room for this match
    current_room = streaming_room_service.get_user_room(db, match_id, current_user.id)
    if current_room:
        return RoomJoinResponse(
            success=True,
            message=f"Already in {current_room['room_name']}",
            room_info=current_room,
            available_rooms=[]
        )
    
    # Find available room
    available_room = streaming_room_service.find_available_room(db, match_id, current_user)
    if not available_room:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to find or create available room"
        )
    
    # Join the room
    success, message, session = streaming_room_service.join_room(
        db, available_room.id, current_user, request.socket_id
    )
    
    if not success:
        # If joining failed, get available rooms for user to choose from
        rooms_info = streaming_room_service.get_room_info(db, match_id)
        available_rooms = [RoomInfo(**room) for room in rooms_info if not room["is_full"]]
        
        return RoomJoinResponse(
            success=False,
            message=message,
            room_info=None,
            available_rooms=available_rooms
        )
    
    # Success - return room info
    room_info = {
        "room_id": available_room.id,
        "room_number": available_room.room_number,
        "room_name": available_room.name,
        "current_users": available_room.current_users,
        "max_capacity": available_room.max_capacity,
        "joined_at": session.joined_at if session else None
    }
    
    return RoomJoinResponse(
        success=True,
        message=message,
        room_info=room_info,
        available_rooms=[]
    )

@router.post("/match/{match_id}/join-specific/{room_id}", response_model=RoomJoinResponse)
async def join_specific_room(
    match_id: int,
    room_id: int,
    request: RoomJoinRequest = RoomJoinRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Join a specific room (when user selects from available rooms)
    """
    # Check if match exists
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )
    
    # Check if room exists and belongs to this match
    room = db.query(StreamingRoom).filter(
        StreamingRoom.id == room_id,
        StreamingRoom.match_id == match_id,
        StreamingRoom.is_active == True
    ).first()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found"
        )
    
    # Leave current room if in one
    current_room = streaming_room_service.get_user_room(db, match_id, current_user.id)
    if current_room:
        streaming_room_service.leave_room(db, current_room["room_id"], current_user.id)
    
    # Join the specific room
    success, message, session = streaming_room_service.join_room(
        db, room_id, current_user, request.socket_id
    )
    
    if not success:
        # If joining failed, get available rooms
        rooms_info = streaming_room_service.get_room_info(db, match_id)
        available_rooms = [RoomInfo(**room_info) for room_info in rooms_info if not room_info["is_full"]]
        
        return RoomJoinResponse(
            success=False,
            message=message,
            room_info=None,
            available_rooms=available_rooms
        )
    
    # Success - return room info
    room_info = {
        "room_id": room.id,
        "room_number": room.room_number,
        "room_name": room.name,
        "current_users": room.current_users,
        "max_capacity": room.max_capacity,
        "joined_at": session.joined_at if session else None
    }
    
    return RoomJoinResponse(
        success=True,
        message=message,
        room_info=room_info,
        available_rooms=[]
    )

@router.post("/match/{match_id}/leave")
async def leave_streaming_room(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Leave current streaming room for a match
    """
    # Get user's current room
    current_room = streaming_room_service.get_user_room(db, match_id, current_user.id)
    if not current_room:
        return {
            "success": True,
            "message": "Not in any room"
        }
    
    # Leave the room
    success, message = streaming_room_service.leave_room(
        db, current_room["room_id"], current_user.id
    )
    
    return {
        "success": success,
        "message": message
    }

@router.get("/match/{match_id}/my-room")
async def get_my_room(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get the room the current user is in for a specific match
    """
    room_info = streaming_room_service.get_user_room(db, match_id, current_user.id)
    
    if not room_info:
        return {
            "in_room": False,
            "room_info": None
        }
    
    return {
        "in_room": True,
        "room_info": room_info
    }