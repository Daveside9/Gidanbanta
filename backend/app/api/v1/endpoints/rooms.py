"""
Match Room Endpoints
Join rooms, unlock chat, manage access
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.match import Match, MatchRoom, MatchStatus
from app.models.wallet import Wallet, Transaction, TransactionType, TransactionStatus
from app.models.chat import ChatMessage, MessageType, ModerationStatus
from app.schemas.chat import MessageCreate, MessageResponse, ChatRoomStatus
from app.middleware.rate_limit import limiter

router = APIRouter()

@router.post("/join/{match_id}")
async def join_match_room(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Join a match room
    - Creates or updates MatchRoom entry
    - Returns chat access status and free messages left
    """
    # Check if match exists
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )
    
    # Check if match is live or scheduled
    if match.status not in [MatchStatus.LIVE, MatchStatus.SCHEDULED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Match is not available"
        )
    
    # Get or create match room entry
    room = db.query(MatchRoom).filter(
        MatchRoom.match_id == match_id,
        MatchRoom.user_id == current_user.id
    ).first()
    
    if not room:
        room = MatchRoom(
            match_id=match_id,
            user_id=current_user.id,
            has_chat_access=False,
            free_messages_used=0
        )
        db.add(room)
    
    # Update last active
    room.last_active = datetime.utcnow()
    db.commit()
    db.refresh(room)
    
    # Calculate free messages left
    free_messages_left = max(0, settings.FREE_MESSAGES_PER_MATCH - room.free_messages_used)
    
    return {
        "match_id": match_id,
        "has_chat_access": room.has_chat_access,
        "free_messages_left": free_messages_left,
        "can_send_message": room.has_chat_access or free_messages_left > 0
    }

@router.post("/unlock-chat/{match_id}")
async def unlock_chat(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Unlock chat for a match
    - Deducts 100 credits from wallet
    - Grants unlimited chat access for the match
    """
    # Check if user can purchase
    if not current_user.can_purchase:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be 18+ and KYC verified to purchase chat access"
        )
    
    # Check if match exists
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )
    
    # Get wallet
    wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    # Check balance
    if wallet.balance < settings.CHAT_UNLOCK_PRICE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient balance. Need ₦{settings.CHAT_UNLOCK_PRICE}"
        )
    
    # Get or create match room
    room = db.query(MatchRoom).filter(
        MatchRoom.match_id == match_id,
        MatchRoom.user_id == current_user.id
    ).first()
    
    if not room:
        room = MatchRoom(
            match_id=match_id,
            user_id=current_user.id,
            has_chat_access=False,
            free_messages_used=0
        )
        db.add(room)
        db.flush()
    
    # Check if already unlocked
    if room.has_chat_access:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chat already unlocked for this match"
        )
    
    # Deduct from wallet
    wallet.balance -= settings.CHAT_UNLOCK_PRICE
    
    # Create transaction
    transaction = Transaction(
        user_id=current_user.id,
        type=TransactionType.CHAT_UNLOCK,
        amount=settings.CHAT_UNLOCK_PRICE,
        status=TransactionStatus.COMPLETED,
        match_id=match_id,
        description=f"Chat unlock for {match.title}",
        completed_at=datetime.utcnow()
    )
    db.add(transaction)
    
    # Grant chat access
    room.has_chat_access = True
    
    db.commit()
    db.refresh(wallet)
    
    return {
        "success": True,
        "message": "Chat unlocked successfully",
        "new_balance": wallet.balance,
        "has_chat_access": True
    }

@router.post("/send-message/{match_id}")
@limiter.limit("30/minute")  # Limit chat messages to 30 per minute
async def send_message(
    request: Request,
    match_id: int,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send and save a chat message
    - Validates message content
    - Checks chat access permissions
    - Saves message to database
    - Tracks free message usage
    """
    # Get match room
    room = db.query(MatchRoom).filter(
        MatchRoom.match_id == match_id,
        MatchRoom.user_id == current_user.id
    ).first()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You haven't joined this match room"
        )
    
    # Check if user can send message
    free_messages_left = max(0, settings.FREE_MESSAGES_PER_MATCH - room.free_messages_used)
    can_send = room.has_chat_access or free_messages_left > 0
    
    if not can_send:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"No messages left. Unlock chat for ₦{settings.CHAT_UNLOCK_PRICE}"
        )
    
    # Save message to database
    chat_message = ChatMessage(
        match_id=match_id,
        user_id=current_user.id,
        type=MessageType.TEXT,
        content=message_data.content,
        moderation_status=ModerationStatus.APPROVED,  # Auto-approve for now
        is_visible=True
    )
    
    db.add(chat_message)
    
    # If using free message, increment counter
    if not room.has_chat_access:
        room.free_messages_used += 1
    
    db.commit()
    db.refresh(chat_message)
    
    # Update free messages left
    free_messages_left = max(0, settings.FREE_MESSAGES_PER_MATCH - room.free_messages_used)
    
    return {
        "success": True,
        "message": "Message sent and saved successfully",
        "message_id": chat_message.id,
        "content": message_data.content,
        "has_chat_access": room.has_chat_access,
        "free_messages_left": free_messages_left,
        "can_send_message": room.has_chat_access or free_messages_left > 0
    }

@router.get("/messages/{match_id}")
async def get_messages(
    match_id: int,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get chat messages for a match
    - Returns recent messages with user info
    - Supports pagination with limit/offset
    - Only shows visible, approved messages
    """
    # Check if user has joined this match room
    room = db.query(MatchRoom).filter(
        MatchRoom.match_id == match_id,
        MatchRoom.user_id == current_user.id
    ).first()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You haven't joined this match room"
        )
    
    # Get messages with user info
    messages = db.query(ChatMessage, User.username).join(
        User, ChatMessage.user_id == User.id
    ).filter(
        ChatMessage.match_id == match_id,
        ChatMessage.is_visible == True,
        ChatMessage.moderation_status == ModerationStatus.APPROVED
    ).order_by(
        ChatMessage.created_at.desc()
    ).limit(limit).offset(offset).all()
    
    # Format messages for response
    formatted_messages = []
    for message, username in messages:
        formatted_messages.append({
            "id": message.id,
            "user_id": message.user_id,
            "username": username,
            "content": message.content,
            "type": message.type.value,
            "created_at": message.created_at.isoformat(),
            "media_url": message.media_url
        })
    
    # Reverse to show oldest first (chronological order)
    formatted_messages.reverse()
    
    return {
        "messages": formatted_messages,
        "total": len(formatted_messages),
        "has_more": len(messages) == limit
    }
