#!/usr/bin/env python3
"""
Test script for the app update API endpoints
"""
import requests
import json

BASE_URL = "http://localhost:8000"  # Adjust if your Django server runs on different port

def test_check_update():
    """Test the check app update endpoint"""
    print("Testing check app update endpoint...")
    
    # Test with version code 1 (should show update if we have version code > 1)
    response = requests.get(f"{BASE_URL}/app/check-update?versionCode=1")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.json()

def test_manage_update():
    """Test the manage app update endpoint (admin)"""
    print("\nTesting manage app update endpoint...")
    
    # Test creating an update (requires admin key)
    admin_key = "your-admin-key-here"  # Replace with actual admin key
    
    update_data = {
        "version": "1.0.1",
        "versionCode": 2,
        "isRequired": False,
        "title": "Bug Fixes and Improvements",
        "message": "This update includes several bug fixes and performance improvements. We recommend updating to the latest version.",
        "downloadUrl": "https://play.google.com/store/apps/details?id=com.ezekielrego.newnoticeboard",
        "active": True
    }
    
    headers = {
        "X-Admin-Key": admin_key,
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{BASE_URL}/admin/app-updates",
        headers=headers,
        json=update_data
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.json()

def test_list_updates():
    """Test listing all updates"""
    print("\nTesting list updates endpoint...")
    
    response = requests.get(f"{BASE_URL}/admin/app-updates")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.json()

if __name__ == "__main__":
    try:
        # Test check update
        check_result = test_check_update()
        
        # Test list updates
        list_result = test_list_updates()
        
        # Uncomment to test creating updates (requires admin key)
        # manage_result = test_manage_update()
        
        print("\n✅ All tests completed!")
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to Django server. Make sure it's running on the correct port.")
    except Exception as e:
        print(f"❌ Error: {e}")
