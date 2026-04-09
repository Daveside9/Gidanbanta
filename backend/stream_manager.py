#!/usr/bin/env python3
"""
Interactive Stream Manager
Simple command-line interface to manage match streams
"""
from app.core.database import SessionLocal
from app.models.match import Match

def interactive_stream_manager():
    """Interactive stream management"""
    db = SessionLocal()
    
    while True:
        print("\n" + "="*50)
        print("🎥 MatchHang Stream Manager")
        print("="*50)
        
        # Show current matches
        matches = db.query(Match).all()
        
        if not matches:
            print("❌ No matches found. Create some matches first.")
            break
        
        print("\n📋 Current Matches:")
        for i, match in enumerate(matches, 1):
            status = "✅ Stream configured" if match.stream_url else "❌ No stream"
            stream_type = ""
            if match.stream_url:
                if ".m3u8" in match.stream_url:
                    stream_type = " (HLS)"
                elif "youtube.com" in match.stream_url or "youtu.be" in match.stream_url:
                    stream_type = " (YouTube)"
                else:
                    stream_type = " (MP4)"
            
            print(f"{i}. {match.title} - {status}{stream_type}")
        
        print("\n🛠️ Options:")
        print("1. Add stream to a match")
        print("2. Remove stream from a match")
        print("3. Add test streams to all matches")
        print("4. View stream details")
        print("5. Quick setup with popular streams")
        print("0. Exit")
        
        choice = input("\nEnter your choice (0-5): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        elif choice == "1":
            add_stream_to_match(db, matches)
        elif choice == "2":
            remove_stream_from_match(db, matches)
        elif choice == "3":
            add_test_streams_to_all(db, matches)
        elif choice == "4":
            view_stream_details(db, matches)
        elif choice == "5":
            quick_setup_popular_streams(db, matches)
        else:
            print("❌ Invalid choice. Please try again.")
    
    db.close()

def add_stream_to_match(db, matches):
    """Add stream URL to a specific match"""
    print("\n📺 Add Stream to Match")
    print("-" * 30)
    
    # Select match
    try:
        match_num = int(input(f"Select match (1-{len(matches)}): ")) - 1
        if match_num < 0 or match_num >= len(matches):
            print("❌ Invalid match number")
            return
    except ValueError:
        print("❌ Please enter a valid number")
        return
    
    match = matches[match_num]
    print(f"Selected: {match.title}")
    
    # Get stream URL
    print("\n🔗 Stream URL Options:")
    print("1. Enter custom URL")
    print("2. Use HLS test stream")
    print("3. Use MP4 test stream")
    print("4. Use YouTube video")
    
    option = input("Choose option (1-4): ").strip()
    
    if option == "1":
        stream_url = input("Enter stream URL: ").strip()
    elif option == "2":
        stream_url = "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8"
        print("Using HLS test stream (Sintel)")
    elif option == "3":
        stream_url = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
        print("Using MP4 test stream (Big Buck Bunny)")
    elif option == "4":
        stream_url = input("Enter YouTube URL (e.g., https://www.youtube.com/watch?v=VIDEO_ID): ").strip()
    else:
        print("❌ Invalid option")
        return
    
    if not stream_url:
        print("❌ No URL provided")
        return
    
    # Update match
    match.stream_url = stream_url
    db.commit()
    
    print(f"✅ Stream added to {match.title}")
    print(f"   URL: {stream_url}")

def remove_stream_from_match(db, matches):
    """Remove stream from a specific match"""
    print("\n🗑️ Remove Stream from Match")
    print("-" * 30)
    
    # Show only matches with streams
    matches_with_streams = [m for m in matches if m.stream_url]
    
    if not matches_with_streams:
        print("❌ No matches have streams configured")
        return
    
    print("Matches with streams:")
    for i, match in enumerate(matches_with_streams, 1):
        print(f"{i}. {match.title}")
    
    try:
        match_num = int(input(f"Select match (1-{len(matches_with_streams)}): ")) - 1
        if match_num < 0 or match_num >= len(matches_with_streams):
            print("❌ Invalid match number")
            return
    except ValueError:
        print("❌ Please enter a valid number")
        return
    
    match = matches_with_streams[match_num]
    match.stream_url = None
    match.stream_key = None
    db.commit()
    
    print(f"✅ Stream removed from {match.title}")

def add_test_streams_to_all(db, matches):
    """Add test streams to all matches"""
    print("\n🧪 Adding Test Streams to All Matches")
    print("-" * 40)
    
    test_streams = [
        "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
        "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
        "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
    ]
    
    for i, match in enumerate(matches):
        stream_url = test_streams[i % len(test_streams)]
        match.stream_url = stream_url
        stream_type = "HLS" if ".m3u8" in stream_url else "MP4"
        print(f"✅ Added {stream_type} stream to: {match.title}")
    
    db.commit()
    print(f"\n🎊 Added test streams to {len(matches)} matches!")

def view_stream_details(db, matches):
    """View detailed stream information"""
    print("\n📋 Stream Details")
    print("-" * 20)
    
    for match in matches:
        print(f"\n🏆 {match.title}")
        print(f"   Status: {match.status}")
        print(f"   Scheduled: {match.scheduled_at}")
        
        if match.stream_url:
            stream_type = "HLS" if ".m3u8" in match.stream_url else \
                         "YouTube" if "youtube.com" in match.stream_url else "MP4"
            print(f"   Stream: ✅ {stream_type}")
            print(f"   URL: {match.stream_url}")
            if match.stream_key:
                print(f"   Key: {match.stream_key}")
        else:
            print(f"   Stream: ❌ Not configured")

def quick_setup_popular_streams(db, matches):
    """Quick setup with popular/demo streams"""
    print("\n⚡ Quick Setup with Popular Streams")
    print("-" * 35)
    
    if len(matches) < 3:
        print("❌ Need at least 3 matches for quick setup")
        return
    
    # Popular demo streams
    popular_streams = [
        {
            "url": "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8",
            "name": "Sintel (HLS Demo)",
            "type": "HLS"
        },
        {
            "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
            "name": "Big Buck Bunny (MP4)",
            "type": "MP4"
        },
        {
            "url": "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
            "name": "Tears of Steel (HLS)",
            "type": "HLS"
        }
    ]
    
    print("Setting up matches with popular demo streams:")
    
    for i, stream in enumerate(popular_streams):
        if i < len(matches):
            match = matches[i]
            match.stream_url = stream["url"]
            print(f"✅ {match.title} → {stream['name']} ({stream['type']})")
    
    db.commit()
    print(f"\n🎊 Quick setup complete! {min(len(matches), len(popular_streams))} matches configured.")
    print("\n💡 Tips:")
    print("   • HLS streams (.m3u8) work best for live content")
    print("   • MP4 streams work well for recorded content")
    print("   • Test on different devices and browsers")

if __name__ == "__main__":
    interactive_stream_manager()