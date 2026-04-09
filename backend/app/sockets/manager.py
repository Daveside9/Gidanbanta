"""
Socket.IO Manager
Handles real-time chat and presence with room capacity management
"""
import socketio
from app.core.config import settings

# Create Socket.IO server
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins=settings.CORS_ORIGINS,
    logger=settings.DEBUG,
    engineio_logger=settings.DEBUG
)

@sio.event
async def connect(sid, environ, auth):
    """Handle client connection"""
    print(f"Client connected: {sid}")
    await sio.emit('connected', {'sid': sid}, room=sid)

@sio.event
async def disconnect(sid):
    """Handle client disconnection"""
    print(f"Client disconnected: {sid}")
    # TODO: Update room capacity when user disconnects

@sio.event
async def join_streaming_room(sid, data):
    """Join a streaming room with capacity management"""
    match_id = data.get('match_id')
    room_id = data.get('room_id')
    user_id = data.get('user_id')
    
    if not all([match_id, room_id, user_id]):
        await sio.emit('error', {
            'message': 'Missing required data: match_id, room_id, user_id'
        }, room=sid)
        return
    
    # Create room name for Socket.IO
    socket_room = f"streaming_room_{room_id}"
    
    # Join the Socket.IO room
    await sio.enter_room(sid, socket_room)
    
    # Get room info (this would need database access)
    await sio.emit('streaming_room_joined', {
        'match_id': match_id,
        'room_id': room_id,
        'socket_room': socket_room,
        'message': f'Joined streaming room {room_id}'
    }, room=sid)
    
    # Notify others in the room
    await sio.emit('user_joined_room', {
        'user_id': user_id,
        'room_id': room_id
    }, room=socket_room, skip_sid=sid)
    
    print(f"Client {sid} joined streaming room {room_id} for match {match_id}")

@sio.event
async def leave_streaming_room(sid, data):
    """Leave a streaming room"""
    room_id = data.get('room_id')
    user_id = data.get('user_id')
    
    if not room_id:
        return
    
    socket_room = f"streaming_room_{room_id}"
    
    # Leave the Socket.IO room
    await sio.leave_room(sid, socket_room)
    
    # Notify others in the room
    if user_id:
        await sio.emit('user_left_room', {
            'user_id': user_id,
            'room_id': room_id
        }, room=socket_room)
    
    await sio.emit('streaming_room_left', {
        'room_id': room_id
    }, room=sid)
    
    print(f"Client {sid} left streaming room {room_id}")

@sio.event
async def join_room(sid, data):
    """Join a match room (legacy - for chat)"""
    room = f"match_{data['match_id']}"
    await sio.enter_room(sid, room)
    await sio.emit('room_joined', {
        'match_id': data['match_id'],
        'room': room
    }, room=sid)
    print(f"Client {sid} joined chat room {room}")

@sio.event
async def leave_room(sid, data):
    """Leave a match room (legacy - for chat)"""
    room = f"match_{data['match_id']}"
    await sio.leave_room(sid, room)
    await sio.emit('room_left', {
        'match_id': data['match_id']
    }, room=sid)
    print(f"Client {sid} left chat room {room}")

@sio.event
async def send_message(sid, data):
    """Send chat message to room"""
    room_id = data.get('room_id')
    match_id = data.get('match_id')
    
    # Determine which room to send to
    if room_id:
        # Send to specific streaming room
        socket_room = f"streaming_room_{room_id}"
    else:
        # Send to general match room (legacy)
        socket_room = f"match_{match_id}"
    
    message = {
        'user_id': data.get('user_id'),
        'username': data.get('username'),
        'content': data.get('content'),
        'type': data.get('type', 'text'),
        'timestamp': data.get('timestamp'),
        'room_id': room_id
    }
    
    await sio.emit('new_message', message, room=socket_room, skip_sid=sid)
    print(f"Message sent to room {socket_room}")

@sio.event
async def send_reaction(sid, data):
    """Send camera reaction to room"""
    room_id = data.get('room_id')
    match_id = data.get('match_id')
    
    # Determine which room to send to
    if room_id:
        socket_room = f"streaming_room_{room_id}"
    else:
        socket_room = f"match_{match_id}"
    
    reaction = {
        'user_id': data.get('user_id'),
        'username': data.get('username'),
        'media_url': data.get('media_url'),
        'type': 'reaction',
        'timestamp': data.get('timestamp'),
        'room_id': room_id
    }
    
    await sio.emit('new_reaction', reaction, room=socket_room, skip_sid=sid)
    print(f"Reaction sent to room {socket_room}")

@sio.event
async def get_room_users(sid, data):
    """Get list of users in a room"""
    room_id = data.get('room_id')
    if room_id:
        socket_room = f"streaming_room_{room_id}"
        # TODO: Get actual user list from database
        await sio.emit('room_users', {
            'room_id': room_id,
            'users': []  # Would be populated from database
        }, room=sid)
