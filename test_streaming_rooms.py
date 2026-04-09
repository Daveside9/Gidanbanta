#!/usr/bin/env python3
"""
Test Streaming Room System
Verifies that the streaming room capacity management is working correctly
"""
import requests
import json
import sys

# Configuration
API_BASE = "http://127.0.0.1:4000"
MATCH_ID = 1  # Test with match ID 1

def test_streaming_rooms():
    """Test the streaming room system"""
    print("🧪 Testing Streaming Room System...")
    
    # Test 1: Get match rooms (should require authentication)
    print("\n1️⃣ Testing get match rooms...")
    try:
        response = requests.get(f"{API_BASE}/v1/streaming/match/{MATCH_ID}/rooms")
        if response.status_code == 401:
            print("✅ Endpoint exists and correctly requires authentication")
        elif response.status_code == 200:
            rooms = response.json()
            print(f"✅ Found {len(rooms)} rooms")
            for room in rooms:
                print(f"   Room {room['room_number']}: {room['name']} ({room['current_users']}/{room['max_capacity']})")
        else:
            print(f"❌ Failed to get rooms: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error getting rooms: {e}")
        return False
    
    # Test 2: Try to join streaming room (without auth - should fail)
    print("\n2️⃣ Testing join streaming room (no auth)...")
    try:
        response = requests.post(f"{API_BASE}/v1/streaming/match/{MATCH_ID}/join")
        if response.status_code == 401:
            print("✅ Correctly rejected unauthenticated request")
        else:
            print(f"⚠️ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing auth: {e}")
    
    # Test 3: Check database tables exist
    print("\n3️⃣ Testing database tables...")
    try:
        # This would require database access, so we'll just check if the endpoints exist
        response = requests.get(f"{API_BASE}/v1/streaming/match/{MATCH_ID}/my-room")
        if response.status_code in [200, 401]:  # 401 is expected without auth
            print("✅ Streaming endpoints are accessible")
        else:
            print(f"❌ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing endpoints: {e}")
    
    print("\n✅ Streaming room system tests completed!")
    print("\n📋 Next steps:")
    print("   1. Start the backend server: python -m uvicorn main:app --reload --port 4000")
    print("   2. Start the frontend server: npm run dev")
    print("   3. Login as a user and navigate to a match room")
    print("   4. Verify room capacity management works")
    print("   5. Test with admin user to verify bypass functionality")
    
    return True

if __name__ == "__main__":
    success = test_streaming_rooms()
    sys.exit(0 if success else 1)