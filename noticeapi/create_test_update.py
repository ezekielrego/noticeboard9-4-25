#!/usr/bin/env python3
"""
Create a test update to verify the update system works
"""
import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'noticeboard_api.settings')
django.setup()

from noticeapp.models import AppUpdate

def create_test_update():
    """Create a test update with version code 2"""
    
    # Check if test update already exists
    existing = AppUpdate.objects.filter(version_code=2).first()
    if existing:
        print("Test update already exists!")
        print(f"Version: {existing.version}")
        print(f"Title: {existing.title}")
        print(f"Active: {existing.active}")
        return existing
    
    # Create new test update
    update = AppUpdate.objects.create(
        version="1.0.1",
        version_code=2,
        is_required=False,
        title="Test Update Available",
        message="This is a test update to verify the update modal is working correctly. You can dismiss this update.",
        download_url="https://play.google.com/store/apps/details?id=com.ezekielrego.newnoticeboard",
        active=True
    )
    
    print("✅ Test update created successfully!")
    print(f"Version: {update.version}")
    print(f"Version Code: {update.version_code}")
    print(f"Title: {update.title}")
    print(f"Required: {update.is_required}")
    print(f"Active: {update.active}")
    
    return update

if __name__ == "__main__":
    try:
        print("🚀 Creating Test Update")
        print("=" * 30)
        
        create_test_update()
        
        print("\n✅ Test update created!")
        print("Now test the app - the update modal should appear!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
