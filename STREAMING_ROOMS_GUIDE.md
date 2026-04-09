# Streaming Room Capacity Management

## Overview
The streaming room system manages user capacity in match rooms with a maximum of 50 users per room. When rooms are full, new rooms are automatically created, and users can select from available rooms.

## Key Features

### 🏠 Room Capacity Management
- **Maximum 50 users per room** (configurable in `StreamingRoomService.MAX_ROOM_CAPACITY`)
- **Automatic room creation** when all existing rooms are full
- **Real-time capacity tracking** with user join/leave events

### 👑 Admin Privileges
- **Admins bypass capacity limits** and can join any room regardless of capacity
- **Admins don't count towards room capacity** (they can observe without taking user slots)
- **Admin role check** via `user.role == UserRole.ADMIN`

### 🎯 Smart Room Assignment
- **Automatic assignment** to available rooms when joining
- **Room selection UI** when all rooms are full (for non-admin users)
- **Persistent room sessions** that survive page refreshes

## Architecture

### Backend Components

#### 1. Database Models (`backend/app/models/match.py`)
```python
class StreamingRoom:
    - match_id: Foreign key to match
    - room_number: Sequential room number (1, 2, 3...)
    - name: Human-readable room name
    - max_capacity: Maximum users (default 50)
    - current_users: Current user count
    - is_full: Boolean flag for quick checks
    - is_active: Soft delete flag

class StreamingRoomSession:
    - room_id: Foreign key to streaming room
    - user_id: Foreign key to user
    - socket_id: Socket.IO session ID
    - joined_at: Timestamp
    - left_at: Timestamp (when user leaves)
    - is_active: Boolean flag
```

#### 2. Service Layer (`backend/app/services/streaming_room_service.py`)
```python
class StreamingRoomService:
    - get_or_create_rooms_for_match(): Get/create rooms for match
    - find_available_room(): Find room with capacity or create new one
    - join_room(): Add user to room with capacity checks
    - leave_room(): Remove user and update capacity
    - get_room_info(): Get room status for all rooms
    - cleanup_inactive_sessions(): Remove stale sessions
```

#### 3. API Endpoints (`backend/app/api/v1/endpoints/streaming.py`)
```
GET /v1/streaming/match/{match_id}/rooms
POST /v1/streaming/match/{match_id}/join
POST /v1/streaming/match/{match_id}/join-specific/{room_id}
POST /v1/streaming/match/{match_id}/leave
GET /v1/streaming/match/{match_id}/my-room
```

#### 4. Socket.IO Manager (`backend/app/sockets/manager.py`)
```python
Events:
- join_streaming_room: Join specific room via socket
- leave_streaming_room: Leave room via socket
- send_message: Send message to room
- user_joined_room: Notify room of new user
- user_left_room: Notify room of user leaving
```

### Frontend Components

#### 1. Match Room Page (`frontend/app/match/[id]/page.tsx`)
- **Room state management** with React hooks
- **Automatic room joining** on page load
- **Room selector modal** when rooms are full
- **Socket.IO integration** for real-time updates

#### 2. Room Selector (`frontend/components/RoomSelector.tsx`)
- **Visual room selection** with capacity indicators
- **Real-time room status** updates
- **Capacity bars** showing room fullness
- **Refresh functionality** to get latest room status

#### 3. Socket Client (`frontend/lib/socket.ts`)
- **Streaming room events** (join/leave/message)
- **Room-specific messaging** with room_id parameter
- **User presence tracking** for capacity management

#### 4. API Client (`frontend/lib/api.ts`)
```typescript
- getMatchRooms(matchId): Get all rooms for match
- joinStreamingRoom(matchId): Auto-join available room
- joinSpecificRoom(matchId, roomId): Join specific room
```

## User Flow

### 1. Joining a Match Room
```
User navigates to /match/[id]
↓
Frontend calls joinStreamingRoom(matchId)
↓
Backend finds available room or creates new one
↓
If successful: User joins room
If room full: Show room selector with available rooms
```

### 2. Room Selection (When Full)
```
All rooms are full
↓
Frontend shows RoomSelector modal
↓
User selects available room
↓
Frontend calls joinSpecificRoom(matchId, roomId)
↓
User joins selected room
```

### 3. Admin Bypass
```
Admin user joins match
↓
Backend checks user.role == UserRole.ADMIN
↓
Admin joins any room regardless of capacity
↓
Admin doesn't count towards room capacity
```

## Configuration

### Room Capacity
```python
# backend/app/services/streaming_room_service.py
class StreamingRoomService:
    MAX_ROOM_CAPACITY = 50  # Change this to adjust capacity
```

### Database Setup
```bash
# Create streaming room tables
python backend/create_streaming_tables.py
```

## Testing

### Manual Testing
1. **Start servers**: Backend (port 4000) and Frontend (port 3000)
2. **Login as regular user** and join a match room
3. **Verify room assignment** and capacity display
4. **Test with multiple users** to verify capacity limits
5. **Login as admin** and verify bypass functionality

### Automated Testing
```bash
# Test streaming room endpoints
python test_streaming_rooms.py
```

## Troubleshooting

### Common Issues

#### 1. Room Not Created
- **Check**: Database tables exist (`streaming_rooms`, `streaming_room_sessions`)
- **Fix**: Run `python backend/create_streaming_tables.py`

#### 2. Capacity Not Enforced
- **Check**: User role detection in `StreamingRoomService.join_room()`
- **Check**: Frontend properly calling streaming room APIs

#### 3. Socket Connection Issues
- **Check**: Socket.IO server running on correct port
- **Check**: CORS settings in socket manager
- **Check**: Frontend socket client connection

#### 4. Room Selector Not Showing
- **Check**: `showRoomSelector` state in match page
- **Check**: `availableRooms` array populated correctly
- **Check**: API response format matches expected structure

### Debug Commands
```bash
# Check room status
curl http://localhost:4000/v1/streaming/match/1/rooms

# Check user's current room (requires auth)
curl -H "Authorization: Bearer <token>" \
     http://localhost:4000/v1/streaming/match/1/my-room
```

## Future Enhancements

### Potential Improvements
1. **Room themes/categories** (e.g., "Family Friendly", "Expert Analysis")
2. **VIP rooms** with higher capacity for premium users
3. **Room moderators** with special privileges
4. **Room statistics** and analytics
5. **Auto-balancing** to distribute users evenly across rooms
6. **Room chat history** persistence
7. **Room-specific features** (polls, reactions, etc.)

### Performance Optimizations
1. **Redis caching** for room status
2. **WebSocket clustering** for horizontal scaling
3. **Database indexing** on frequently queried fields
4. **Connection pooling** for database operations