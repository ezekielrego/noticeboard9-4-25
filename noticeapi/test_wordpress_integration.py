#!/usr/bin/env python3
"""
Test script for WordPress Integration API
Run this script to test the WordPress integration functionality
"""

import requests
import json
import sys
import os

# Add the Django project to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Django setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'noticeboard_api.settings')

import django
django.setup()

from wordpress_integration.services import WordPressIntegrationService
from noticeapp.models import NoticeUser

def test_wordpress_connection():
    """Test WordPress database connection"""
    print("Testing WordPress database connection...")
    
    try:
        wp_service = WordPressIntegrationService()
        
        # Test connection by getting a simple count
        with wp_service.listing_manager.wp_db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM wp_posts WHERE post_type = 'listing'")
            count = cursor.fetchone()[0]
            print(f"✅ WordPress connection successful. Found {count} existing listings.")
            return True
            
    except Exception as e:
        print(f"❌ WordPress connection failed: {str(e)}")
        return False

def test_user_creation():
    """Test WordPress user creation"""
    print("\nTesting WordPress user creation...")
    
    try:
        wp_service = WordPressIntegrationService()
        
        # Create a test NoticeUser
        test_user, created = NoticeUser.objects.get_or_create(
            email='test@wordpress-integration.co.zw',
            defaults={
                'password_hash': 'test_hash_123',
                'display_name': 'Test WordPress User'
            }
        )
        
        # Create WordPress user
        wp_user_id = wp_service.user_manager.get_or_create_wp_user(test_user)
        print(f"✅ WordPress user created/found with ID: {wp_user_id}")
        
        return wp_user_id
        
    except Exception as e:
        print(f"❌ WordPress user creation failed: {str(e)}")
        return None

def test_listing_creation():
    """Test WordPress listing creation"""
    print("\nTesting WordPress listing creation...")
    
    try:
        wp_service = WordPressIntegrationService()
        
        # Get test user
        test_user = NoticeUser.objects.get(email='test@wordpress-integration.co.zw')
        
        # Test listing data
        listing_data = {
            'title': 'Test WordPress Integration Listing',
            'description': 'This is a test listing created via the WordPress integration API to verify functionality.',
            'tagline': 'Test Integration',
            'phone': '+263 77 123 4567',
            'email': 'test@wordpress-integration.co.zw',
            'website': 'https://test-integration.co.zw',
            'address': '123 Test Street, Harare, Zimbabwe',
            'lat': '-17.8292',
            'lng': '31.0522',
            'price_range': '$$',
            'minimum_price': '10',
            'maximum_price': '50',
            'social_networks': {
                'facebook': 'https://facebook.com/test-integration',
                'twitter': 'https://twitter.com/test-integration'
            },
            'gallery': [
                {
                    'src': 'https://example.com/test-image.jpg',
                    'id': '999',
                    'fileName': 'test-image.jpg'
                }
            ],
            'videos': [
                {
                    'src': 'https://youtube.com/watch?v=test123',
                    'name': 'Test Video'
                }
            ],
            'categories': [],
            'tags': [],
            'post_type': 'listing',
            'plan_id': 1,
            'custom_sections': {
                'test_field': 'Test value',
                'integration_test': 'WordPress Integration API'
            }
        }
        
        # Create listing
        result = wp_service.create_listing_from_noticeapp(test_user, listing_data)
        
        if result['success']:
            print(f"✅ WordPress listing created successfully!")
            print(f"   - WordPress Listing ID: {result['wp_listing_id']}")
            print(f"   - WordPress User ID: {result['wp_user_id']}")
            print(f"   - Message: {result['message']}")
            return result['wp_listing_id']
        else:
            print(f"❌ WordPress listing creation failed: {result['error']}")
            return None
            
    except Exception as e:
        print(f"❌ WordPress listing creation failed: {str(e)}")
        return None

def test_listing_retrieval(wp_listing_id):
    """Test WordPress listing retrieval"""
    print(f"\nTesting WordPress listing retrieval for ID: {wp_listing_id}...")
    
    try:
        wp_service = WordPressIntegrationService()
        
        listing_data = wp_service.get_listing_from_wordpress(wp_listing_id)
        
        if listing_data:
            print("✅ WordPress listing retrieved successfully!")
            print(f"   - Title: {listing_data['title']}")
            print(f"   - Post Type: {listing_data['post_type']}")
            print(f"   - Status: {listing_data['status']}")
            print(f"   - Author ID: {listing_data['author_id']}")
            print(f"   - Created: {listing_data['created_at']}")
            print(f"   - Meta fields: {len(listing_data['meta'])} fields")
            return True
        else:
            print("❌ WordPress listing retrieval failed: Listing not found")
            return False
            
    except Exception as e:
        print(f"❌ WordPress listing retrieval failed: {str(e)}")
        return False

def test_api_endpoints():
    """Test API endpoints"""
    print("\nTesting API endpoints...")
    
    base_url = "http://localhost:8000"  # Adjust if different
    
    # Test external API endpoint
    test_data = {
        "email": "api-test@wordpress-integration.co.zw",
        "display_name": "API Test User",
        "title": "API Test Listing",
        "description": "This listing was created via the external API endpoint",
        "tagline": "API Test",
        "phone": "+263 77 999 9999",
        "post_type": "listing"
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/wordpress/external/create/",
            headers={
                "X-API-Key": "your-secret-api-key",
                "Content-Type": "application/json"
            },
            json=test_data,
            timeout=10
        )
        
        if response.status_code == 201:
            result = response.json()
            print("✅ External API endpoint working!")
            print(f"   - WordPress Listing ID: {result.get('wp_listing_id')}")
            print(f"   - Message: {result.get('message')}")
            return True
        else:
            print(f"❌ External API endpoint failed: {response.status_code}")
            print(f"   - Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ External API endpoint test failed: {str(e)}")
        print("   - Make sure Django server is running on localhost:8000")
        return False

def cleanup_test_data():
    """Clean up test data"""
    print("\nCleaning up test data...")
    
    try:
        # Clean up NoticeUser
        NoticeUser.objects.filter(email__contains='wordpress-integration').delete()
        print("✅ Test NoticeUser data cleaned up")
        
        # Note: WordPress data cleanup would require direct database access
        print("ℹ️  WordPress test data remains (can be cleaned manually if needed)")
        
    except Exception as e:
        print(f"⚠️  Cleanup warning: {str(e)}")

def main():
    """Main test function"""
    print("🚀 WordPress Integration API Test Suite")
    print("=" * 50)
    
    # Test 1: Database connection
    if not test_wordpress_connection():
        print("\n❌ WordPress connection test failed. Exiting.")
        return
    
    # Test 2: User creation
    wp_user_id = test_user_creation()
    if not wp_user_id:
        print("\n❌ WordPress user creation test failed. Exiting.")
        return
    
    # Test 3: Listing creation
    wp_listing_id = test_listing_creation()
    if not wp_listing_id:
        print("\n❌ WordPress listing creation test failed. Exiting.")
        return
    
    # Test 4: Listing retrieval
    if not test_listing_retrieval(wp_listing_id):
        print("\n❌ WordPress listing retrieval test failed.")
    
    # Test 5: API endpoints (optional)
    print("\n" + "=" * 50)
    print("Testing API endpoints (requires Django server running)...")
    test_api_endpoints()
    
    # Cleanup
    print("\n" + "=" * 50)
    cleanup_test_data()
    
    print("\n🎉 WordPress Integration API Test Suite Complete!")
    print("\nNext steps:")
    print("1. Start Django server: python manage.py runserver")
    print("2. Test API endpoints with Postman or cURL")
    print("3. Integrate with your mobile app")
    print("4. Update API key in production")

if __name__ == "__main__":
    main()
