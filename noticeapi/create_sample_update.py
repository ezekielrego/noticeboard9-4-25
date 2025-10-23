#!/usr/bin/env python3
"""
Script to create a sample app update for testing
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

def create_sample_update():
    """Create a sample app update"""
    
    # Check if update already exists
    existing = AppUpdate.objects.filter(version_code=2).first()
    if existing:
        print("Sample update already exists!")
        print(f"Version: {existing.version}")
        print(f"Title: {existing.title}")
        print(f"Required: {existing.is_required}")
        return existing
    
    # Create new update
    update = AppUpdate.objects.create(
        version="1.0.1",
        version_code=2,
        is_required=False,
        title="Bug Fixes and Improvements",
        message="This update includes several bug fixes and performance improvements. We recommend updating to the latest version for the best experience.",
        download_url="https://play.google.com/store/apps/details?id=com.ezekielrego.newnoticeboard",
        active=True
    )
    
    print("✅ Sample update created successfully!")
    print(f"Version: {update.version}")
    print(f"Version Code: {update.version_code}")
    print(f"Title: {update.title}")
    print(f"Required: {update.is_required}")
    print(f"Active: {update.active}")
    
    return update

def create_required_update():
    """Create a required update"""
    
    # Check if required update already exists
    existing = AppUpdate.objects.filter(version_code=3).first()
    if existing:
        print("Required update already exists!")
        return existing
    
    # Create required update
    update = AppUpdate.objects.create(
        version="1.0.2",
        version_code=3,
        is_required=True,
        title="Critical Security Update",
        message="This is a critical security update that must be installed. The app will not function properly without this update.",
        download_url="https://play.google.com/store/apps/details?id=com.ezekielrego.newnoticeboard",
        active=True
    )
    
    print("✅ Required update created successfully!")
    print(f"Version: {update.version}")
    print(f"Version Code: {update.version_code}")
    print(f"Title: {update.title}")
    print(f"Required: {update.is_required}")
    
    return update

def list_all_updates():
    """List all app updates"""
    updates = AppUpdate.objects.all().order_by('-version_code')
    
    print(f"\n📱 All App Updates ({updates.count()} total):")
    print("-" * 50)
    
    for update in updates:
        status = "🟢 Active" if update.active else "🔴 Inactive"
        required = "⚠️ Required" if update.is_required else "📱 Optional"
        
        print(f"Version: {update.version} (Code: {update.version_code})")
        print(f"Title: {update.title}")
        print(f"Status: {status} | {required}")
        print(f"Created: {update.created_at}")
        print("-" * 30)

if __name__ == "__main__":
    try:
        print("🚀 App Update Management Script")
        print("=" * 40)
        
        # Create sample updates
        create_sample_update()
        create_required_update()
        
        # List all updates
        list_all_updates()
        
        print("\n✅ Script completed successfully!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
