"""
Chat Message Schemas
Validation for chat messages and reactions
"""
from pydantic import BaseModel, validator, Field
from typing import Optional
from datetime import datetime
import re

class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=500)
    type: str = Field(default="text", pattern="^(text|emoji|reaction)$")
    
    @validator('content')
    def validate_content(cls, v):
        if not v or not v.strip():
            raise ValueError('Message cannot be empty')
        
        # Remove excessive whitespace
        v = re.sub(r'\s+', ' ', v.strip())
        
        # Basic profanity filter (extend as needed)
        profanity_words = ['spam', 'scam', 'hack', 'cheat']  # Add more as needed
        content_lower = v.lower()
        for word in profanity_words:
            if word in content_lower:
                raise ValueError(f'Message contains inappropriate content')
        
        # No URLs allowed
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        if re.search(url_pattern, v):
            raise ValueError('URLs are not allowed in messages')
        
        # No email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        if re.search(email_pattern, v):
            raise ValueError('Email addresses are not allowed')
        
        # No phone numbers (Nigerian format)
        phone_pattern = r'(\+234|0)[789][01]\d{8}'
        if re.search(phone_pattern, v):
            raise ValueError('Phone numbers are not allowed')
        
        return v

class MessageResponse(BaseModel):
    id: int
    user_id: int
    username: str
    content: str
    type: str
    created_at: datetime
    is_moderated: bool = False
    
    class Config:
        from_attributes = True

class ReactionCreate(BaseModel):
    media_url: str = Field(..., max_length=500)
    type: str = Field(default="reaction", pattern="^reaction$")
    
    @validator('media_url')
    def validate_media_url(cls, v):
        # Basic URL validation
        if not v.startswith(('http://', 'https://')):
            raise ValueError('Invalid media URL')
        
        # Check file extension
        allowed_extensions = ['.mp4', '.webm', '.mov']
        if not any(v.lower().endswith(ext) for ext in allowed_extensions):
            raise ValueError('Only video files are allowed')
        
        return v

class ChatRoomStatus(BaseModel):
    match_id: int
    has_chat_access: bool
    free_messages_left: int
    can_send_message: bool
    total_messages: int = 0
    active_users: int = 0