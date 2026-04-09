#!/usr/bin/env python3
"""
Add Test Stream URLs to Matches
This script adds working test stream URLs to your matches for testing real streaming
"""
from app.core.database import SessionLocal
from app.models.match import Match

def add_test_streams():
    """Add test stream URLs to existing matches"""
    db = SessionLocal()
    
    print("🎥 Adding test stream URLs to matches...")
    
    # Get all matches
    matches = db.query(Match).all()
    
    if not matches:
        print("❌ No matches found. Create some matches first.")
        db.close()
        return
    
    # Test stream URLs (these are real, working test streams)
    test_streams = [
        {
            "name": "Big Buck Bunny (MP4)",
            "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
            "type": "mp4"
        },
        {
            "name": "Sintel (HLS)",
            "url": "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8",
            "type": "hls"
        },
        {
            "name": "Tears of Steel (HLS)",
            "url": "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
            "type": "hls"
        },
        {
            "name": "Elephant Dream (MP4)",
            "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
            "type": "mp4"
        },
        {
            "name": "For Bigger Blazes (MP4)",
            "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4",
            "type": "mp4"
        },
        {
            "name": "Apple HLS Test Stream",
            "url": "https://devstreaming-cdn.apple.com/videos/streaming/examples/img_bipbop_adv_example_fmp4/master.m3u8",
            "type": "hls"
        }
    ]
    
    # Add streams to matches
    for i, match in enumerate(matches):
        if i < len(test_streams):
            stream = test_streams[i]
            match.stream_url = stream["url"]
            print(f"✅ Added {stream['type'].upper()} stream to match: {match.title}")
            print(f"   Stream: {stream['name']}")
        else:
            # Cycle through streams if more matches than streams
            stream = test_streams[i % len(test_streams)]
            match.stream_url = stream["url"]
            print(f"✅ Added {stream['type'].upper()} stream to match: {match.title}")
            print(f"   Stream: {stream['name']} (cycled)")
    
    # Commit changes
    db.commit()
    print(f"\n🎊 Successfully added streams to {len(matches)} matches!")
    
    # Show summary
    print("\n📋 Stream Summary:")
    for match in matches:
        stream_type = "HLS" if ".m3u8" in match.stream_url else "MP4"
        print(f"   {match.title}: {stream_type} stream configured")
    
    print("\n🚀 Next steps:")
    print("   1. Start your frontend and backend servers")
    print("   2. Navigate to a match room")
    print("   3. You should now see real video streams!")
    print("   4. Test on different devices and browsers")
    
    db.close()

def add_youtube_test_streams():
    """Add YouTube test streams (for demonstration)"""
    db = SessionLocal()
    
    print("📺 Adding YouTube test streams...")
    
    matches = db.query(Match).limit(2).all()
    
    # YouTube test videos (these are public, safe-to-use videos)
    youtube_streams = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # Rick Roll (classic test)
        "https://www.youtube.com/watch?v=jNQXAC9IVRw",  # Me at the zoo (first YouTube video)
    ]
    
    for i, match in enumerate(matches):
        if i < len(youtube_streams):
            match.stream_url = youtube_streams[i]
            print(f"✅ Added YouTube stream to match: {match.title}")
    
    db.commit()
    print("🎊 YouTube streams added!")
    print("Note: YouTube streams will be embedded as iframes")
    
    db.close()

def remove_all_streams():
    """Remove all stream URLs from matches"""
    db = SessionLocal()
    
    matches = db.query(Match).all()
    for match in matches:
        match.stream_url = None
        match.stream_key = None
    
    db.commit()
    print(f"🧹 Removed streams from {len(matches)} matches")
    db.close()

def show_current_streams():
    """Show current stream configuration"""
    db = SessionLocal()
    
    matches = db.query(Match).all()
    
    print("📋 Current Stream Configuration:")
    print("=" * 50)
    
    for match in matches:
        if match.stream_url:
            stream_type = "HLS" if ".m3u8" in match.stream_url else \
                         "YouTube" if "youtube.com" in match.stream_url or "youtu.be" in match.stream_url else \
                         "MP4"
            print(f"✅ {match.title}")
            print(f"   Type: {stream_type}")
            print(f"   URL: {match.stream_url[:60]}...")
        else:
            print(f"❌ {match.title}: No stream configured")
        print()
    
    db.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "add":
            add_test_streams()
        elif command == "youtube":
            add_youtube_test_streams()
        elif command == "remove":
            remove_all_streams()
        elif command == "show":
            show_current_streams()
        else:
            print("Usage: python add_test_streams.py [add|youtube|remove|show]")
    else:
        # Default action
        add_test_streams()