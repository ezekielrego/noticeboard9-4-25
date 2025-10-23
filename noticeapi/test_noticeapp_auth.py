#!/usr/bin/env python3
"""
Test script for NoticeApp JWT authentication with WordPress integration
"""

import requests
import json
from datetime import datetime, timedelta, timezone as dt_timezone
import jwt
from django.conf import settings
import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'noticeboard_api.settings')
django.setup()

from noticeapp.models import NoticeUser

def create_test_jwt_token():
    """Create a test JWT token for a NoticeUser"""
    # Get or create a test user
    test_user, created = NoticeUser.objects.get_or_create(
        email='test@noticeboard.co.zw',
        defaults={
            'password_hash': 'test_hash',
            'display_name': 'Test User'
        }
    )
    
    # Create JWT token
    payload = {
        'user_id': test_user.id,
        'email': test_user.email,
        'exp': datetime.now(dt_timezone.utc) + timedelta(days=30),
        'iat': datetime.now(dt_timezone.utc),
        'typ': 'JWT',
    }
    
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
    return token, test_user

def test_wordpress_endpoints():
    """Test WordPress integration endpoints"""
    base_url = 'https://noticeapi.noticeboard.co.zw/api/wordpress'
    
    # Create test JWT token
    token, user = create_test_jwt_token()
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    print(f"Testing with user: {user.email} (ID: {user.id})")
    print(f"JWT Token: {token[:50]}...")
    print()
    
    # Test debug endpoint
    print("1. Testing debug endpoint...")
    try:
        response = requests.get(f'{base_url}/debug-auth/', headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Success: {data.get('success')}")
            debug_info = data.get('debug_info', {})
            print(f"   NoticeApp Auth: {debug_info.get('noticeapp_auth_result')}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Exception: {e}")
    print()
    
    # Test categories endpoint
    print("2. Testing categories endpoint...")
    try:
        response = requests.get(f'{base_url}/categories/', headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Success: {data.get('success')}")
            print(f"   Categories count: {len(data.get('data', []))}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Exception: {e}")
    print()
    
    # Test user sync endpoint
    print("3. Testing user sync endpoint...")
    try:
        response = requests.post(f'{base_url}/sync-user/', headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Success: {data.get('success')}")
            print(f"   WP User ID: {data.get('wp_user_id')}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Exception: {e}")
    print()
    
    # Test create listing endpoint
    print("4. Testing create listing endpoint...")
    listing_data = {
        'title': 'Test Listing from API',
        'description': 'This is a test listing created via the WordPress integration API',
        'tagline': 'Test Tagline',
        'phone': '+263 77 123 4567',
        'email': 'test@business.co.zw',
        'address': '123 Test Street, Harare, Zimbabwe',
        'post_type': 'listing',
        'plan_id': 1
    }
    
    try:
        response = requests.post(f'{base_url}/create/', 
                               headers=headers, 
                               json=listing_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 201:
            data = response.json()
            print(f"   Success: {data.get('success')}")
            print(f"   WP Listing ID: {data.get('wp_listing_id')}")
            print(f"   Notice Listing ID: {data.get('notice_listing_id')}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Exception: {e}")
    print()

if __name__ == '__main__':
    print("Testing NoticeApp JWT Authentication with WordPress Integration")
    print("=" * 60)
    test_wordpress_endpoints()
    print("Test completed!")
