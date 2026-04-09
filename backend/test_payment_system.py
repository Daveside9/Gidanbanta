#!/usr/bin/env python3
"""
Test Payment System
Tests the payment integration with mock data
"""
import requests
import json

# Configuration
API_BASE = "http://127.0.0.1:4000"

def test_payment_system():
    """Test the payment system endpoints"""
    print("💳 Testing Payment System...")
    
    # Test 1: Test payment creation (without auth - should fail)
    print("\n1️⃣ Testing payment creation (no auth)...")
    try:
        response = requests.post(f"{API_BASE}/v1/wallet/top-up", json={
            "amount": 1000,
            "provider": "opay"
        })
        
        if response.status_code == 401:
            print("✅ Correctly rejected unauthenticated request")
        else:
            print(f"⚠️ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing payment creation: {e}")
    
    # Test 2: Test wallet endpoint
    print("\n2️⃣ Testing wallet endpoint...")
    try:
        response = requests.get(f"{API_BASE}/v1/wallet/")
        if response.status_code == 401:
            print("✅ Wallet endpoint requires authentication")
        else:
            print(f"⚠️ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing wallet: {e}")
    
    # Test 3: Test payment providers are configured
    print("\n3️⃣ Testing payment service configuration...")
    try:
        from app.services.payment_service import payment_service
        providers = list(payment_service.providers.keys())
        print(f"✅ Payment providers configured: {', '.join(providers)}")
        
        # Test provider initialization
        for provider_name in providers:
            provider = payment_service.providers[provider_name]
            print(f"   {provider_name.title()}: {provider.name} - {provider.base_url}")
    except Exception as e:
        print(f"❌ Error testing payment service: {e}")
    
    print("\n✅ Payment system tests completed!")
    print("\n📋 Next steps:")
    print("   1. Login to your frontend application")
    print("   2. Navigate to the wallet page")
    print("   3. Try to top up your wallet")
    print("   4. You should see the new payment interface")
    print("   5. Test with different payment providers")
    
    return True

def test_payment_flow_simulation():
    """Simulate a complete payment flow"""
    print("\n🔄 Simulating Payment Flow...")
    
    try:
        from app.services.payment_service import payment_service
        from app.models.user import User
        from app.core.database import SessionLocal
        
        # Create a mock user for testing
        db = SessionLocal()
        
        # Get a test user (assuming one exists)
        test_user = db.query(User).first()
        if not test_user:
            print("❌ No test user found. Create a user first.")
            return
        
        print(f"📝 Testing with user: {test_user.username}")
        
        # Test payment creation
        result = payment_service.create_payment(
            provider="opay",
            amount=1000.0,
            user=test_user
        )
        
        if result.get("success"):
            print("✅ Payment creation successful")
            print(f"   Reference: {result['reference']}")
            print(f"   Provider: {result['provider']}")
            print(f"   Amount: ₦{result['amount']}")
            
            # Test payment verification (mock)
            verification = payment_service.verify_payment(
                provider=result['provider'],
                reference=result['reference']
            )
            
            if verification.get("success"):
                print("✅ Payment verification successful")
                print(f"   Status: {verification['status']}")
            else:
                print(f"❌ Payment verification failed: {verification.get('error')}")
        else:
            print(f"❌ Payment creation failed: {result.get('error')}")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Payment flow simulation error: {e}")

if __name__ == "__main__":
    test_payment_system()
    test_payment_flow_simulation()