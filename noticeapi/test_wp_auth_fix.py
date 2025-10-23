#!/usr/bin/env python3
"""
Test script for WordPress Integration API authentication fix
"""

import requests
import json

def test_wordpress_api_auth():
    """Test WordPress Integration API with JWT authentication"""
    
    # Base URLs
    social_api_url = 'https://noticeapi.noticeboard.co.zw'
    wp_api_url = 'https://noticeapi.noticeboard.co.zw/api/wordpress'
    
    print("🔧 Testing WordPress Integration API Authentication Fix")
    print("=" * 60)
    
    # Step 1: Get JWT token from Social API
    print("1. Getting JWT token from Social API...")
    
    # You'll need to replace these with actual credentials
    login_data = {
        "email": "test@example.com",  # Replace with actual email
        "password": "password123"     # Replace with actual password
    }
    
    try:
        # Try to get token from social API
        login_response = requests.post(
            f"{social_api_url}/auth/login",
            json=login_data,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        if login_response.status_code == 200:
            token_data = login_response.json()
            jwt_token = token_data.get('access_token') or token_data.get('token')
            
            if jwt_token:
                print(f"   ✅ Token obtained: {jwt_token[:50]}...")
                
                # Step 2: Test WordPress API with the token
                print("\n2. Testing WordPress API endpoints...")
                
                headers = {
                    'Authorization': f'Bearer {jwt_token}',
                    'Content-Type': 'application/json'
                }
                
                # Test debug endpoint
                print("   Testing debug endpoint...")
                debug_response = requests.get(f"{wp_api_url}/debug-auth/", headers=headers)
                print(f"   Status: {debug_response.status_code}")
                if debug_response.status_code == 200:
                    debug_data = debug_response.json()
                    print(f"   ✅ Debug successful: {debug_data.get('success')}")
                    jwt_auth = debug_data.get('debug_info', {}).get('jwt_auth_result')
                    if jwt_auth:
                        print(f"   ✅ JWT Auth: {jwt_auth.get('authenticated')}")
                        print(f"   ✅ User: {jwt_auth.get('user_email')}")
                else:
                    print(f"   ❌ Debug failed: {debug_response.text}")
                
                # Test categories endpoint
                print("\n   Testing categories endpoint...")
                categories_response = requests.get(f"{wp_api_url}/categories/", headers=headers)
                print(f"   Status: {categories_response.status_code}")
                if categories_response.status_code == 200:
                    categories_data = categories_response.json()
                    print(f"   ✅ Categories successful: {categories_data.get('success')}")
                    print(f"   ✅ Categories count: {len(categories_data.get('data', []))}")
                else:
                    print(f"   ❌ Categories failed: {categories_response.text}")
                
                # Test user sync endpoint
                print("\n   Testing user sync endpoint...")
                sync_response = requests.post(f"{wp_api_url}/sync-user/", headers=headers)
                print(f"   Status: {sync_response.status_code}")
                if sync_response.status_code == 200:
                    sync_data = sync_response.json()
                    print(f"   ✅ User sync successful: {sync_data.get('success')}")
                    print(f"   ✅ WP User ID: {sync_data.get('wp_user_id')}")
                else:
                    print(f"   ❌ User sync failed: {sync_response.text}")
                
            else:
                print("   ❌ No token found in response")
                print(f"   Response: {login_response.text}")
        else:
            print(f"   ❌ Login failed: {login_response.status_code}")
            print(f"   Response: {login_response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request error: {e}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("Test completed!")

if __name__ == '__main__':
    test_wordpress_api_auth()
