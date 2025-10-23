# Django shell script to migrate WordPress listings to Django
# Run this in: python manage.py shell

import os
import django
from django.conf import settings
from django.core.files import File
from django.core.files.base import ContentFile
from django.utils import timezone
from datetime import datetime
import requests
from urllib.parse import urljoin
import tempfile

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'noticeboard_api.settings')
django.setup()

from core.models import User, Business, Product, Category, BusinessLocation, BusinessMedia
from django.db import connections

def get_wordpress_connection():
    """Get connection to WordPress database"""
    return connections['wordpress']

def get_django_connection():
    """Get connection to Django database"""
    return connections['default']

def migrate_listings():
    """Migrate WordPress listings to Django"""
    
    # Get admin user (ID 11)
    try:
        admin_user = User.objects.get(id=11)
        print(f"Found admin user: {admin_user.email}")
    except User.DoesNotExist:
        print("Admin user with ID 11 not found. Creating...")
        admin_user = User.objects.create(
            id=11,
            username='realego01',
            email='realego01@gmail.com',
            first_name='Admin',
            last_name='User',
            is_staff=True,
            is_superuser=True,
            user_type='business'
        )
        admin_user.set_password('your_password_here')
        admin_user.save()
        print(f"Created admin user: {admin_user.email}")

    # Create categories for different post types
    categories = {
        'listing': Category.objects.get_or_create(id=13, defaults={
            'name': 'Listings',
            'slug': 'listings',
            'description': 'Business listings migrated from WordPress'
        })[0],
        'event': Category.objects.get_or_create(id=14, defaults={
            'name': 'Events',
            'slug': 'events', 
            'description': 'Events migrated from WordPress'
        })[0],
        'post': Category.objects.get_or_create(id=15, defaults={
            'name': 'Posts',
            'slug': 'posts',
            'description': 'Posts migrated from WordPress'
        })[0],
        'renthouse': Category.objects.get_or_create(id=16, defaults={
            'name': 'Rent Houses',
            'slug': 'rent-houses',
            'description': 'Rent houses migrated from WordPress'
        })[0],
        'restaurant': Category.objects.get_or_create(id=17, defaults={
            'name': 'Restaurants',
            'slug': 'restaurants',
            'description': 'Restaurants migrated from WordPress'
        })[0]
    }
    
    print("Categories created/updated:")
    for post_type, category in categories.items():
        print(f"  {post_type}: {category.name}")

    # WordPress database connection
    wp_conn = get_wordpress_connection()
    
    # Get ALL posts regardless of images first
    with wp_conn.cursor() as cursor:
        cursor.execute("""
            SELECT 
                p.ID,
                p.post_title,
                p.post_content,
                p.post_type,
                p.post_status,
                p.post_date,
                p.post_author
            FROM M59jxEQP_posts p
            WHERE p.post_type IN ('listing', 'event', 'post', 'renthouse', 'restaurant')
            AND p.post_status = 'publish'
            ORDER BY p.post_type, p.post_date DESC
        """)
        all_posts = cursor.fetchall()
        print(f"Found {len(all_posts)} total posts to migrate")

    # Process each listing
    for post_data in all_posts:
        wp_id, title, content, post_type, status, post_date, author = post_data
        
        try:
            print(f"\nProcessing: {title} (Type: {post_type})")
            
            # Get the appropriate category
            category = categories.get(post_type, categories['listing'])
            
            # Create business
            business, created = Business.objects.get_or_create(
                name=title,
                defaults={
                    'owner': admin_user,
                    'description': content or f"Business: {title}",
                    'status': 'active',
                    'is_verified': True
                }
            )
            
            if created:
                print(f"Created business: {business.name} in category: {category.name}")
                # Add category to business
                business.categories.add(category)
            else:
                print(f"Business already exists: {business.name}")
            
            # Create product from the listing (now with business field)
            product, product_created = Product.objects.get_or_create(
                name=title,
                business=business,  # This will now work after the migration
                defaults={
                    'category': category,
                    'description': content or f"Product: {title}",
                    'price': 0.00,  # Default price
                    'quantity': 1,
                    'unit': 'piece',
                    'status': 'active',
                    'is_verified': True,
                    'is_featured': False
                }
            )
            
            if product_created:
                print(f"Created product: {product.name}")
            else:
                print(f"Product already exists: {product.name}")
            
            # Now try to get images for this post
            try:
                with wp_conn.cursor() as cursor:
                    # Check for gallery meta
                    cursor.execute("""
                        SELECT meta_value FROM M59jxEQP_postmeta 
                        WHERE post_id = %s AND meta_key = 'gallery'
                    """, [wp_id])
                    gallery_data = cursor.fetchone()
                    
                    if gallery_data and gallery_data[0]:
                        print(f"  Found gallery data: {gallery_data[0][:100]}...")
                        
                        # Try to extract image URLs from gallery data
                        import re
                        # Look for URLs in the gallery data
                        image_urls = re.findall(r'https?://[^\s"<>]+\.(?:jpg|jpeg|png|gif|webp)', str(gallery_data[0]))
                        
                        if not image_urls:
                            # Look for relative paths
                            image_paths = re.findall(r'wp-content/uploads/[^\s"<>]+\.(?:jpg|jpeg|png|gif|webp)', str(gallery_data[0]))
                            if image_paths:
                                # Convert to full URLs using your domain
                                base_url = "https://yourdomain.com/"  # Replace with actual domain
                                image_urls = [base_url + path for path in image_paths]
                        
                        # Create business media for images
                        for i, image_url in enumerate(image_urls[:5]):  # Limit to 5 images
                            try:
                                media = BusinessMedia.objects.create(
                                    business=business,
                                    media_type='image',
                                    file=image_url,  # Store URL for now
                                    caption=f"Image {i+1} for {title}",
                                    is_featured=(i == 0)  # First image is featured
                                )
                                print(f"  Added image: {image_url}")
                            except Exception as e:
                                print(f"  Error adding image {image_url}: {e}")
                    
                    # Also check for featured image
                    cursor.execute("""
                        SELECT meta_value FROM M59jxEQP_postmeta 
                        WHERE post_id = %s AND meta_key = '_thumbnail_id'
                    """, [wp_id])
                    featured_img = cursor.fetchone()
                    
                    if featured_img and featured_img[0]:
                        print(f"  Found featured image ID: {featured_img[0]}")
                        
                        # Get the actual image URL from attachments table
                        cursor.execute("""
                            SELECT guid FROM M59jxEQP_posts 
                            WHERE ID = %s AND post_type = 'attachment'
                        """, [featured_img[0]])
                        img_url = cursor.fetchone()
                        
                        if img_url and img_url[0]:
                            try:
                                media = BusinessMedia.objects.create(
                                    business=business,
                                    media_type='image',
                                    file=img_url[0],
                                    caption=f"Featured image for {title}",
                                    is_featured=True
                                )
                                print(f"  Added featured image: {img_url[0]}")
                            except Exception as e:
                                print(f"  Error adding featured image: {e}")
                                
            except Exception as e:
                print(f"  Error processing images: {e}")
            
            # Add location if available
            try:
                with wp_conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT meta_value FROM M59jxEQP_postmeta 
                        WHERE post_id = %s AND meta_key IN ('address', 'location', 'city', 'wiloke_listing_data')
                    """, [wp_id])
                    location_data = cursor.fetchone()
                    
                    if location_data and location_data[0]:
                        location, loc_created = BusinessLocation.objects.get_or_create(
                            business=business,
                            address=location_data[0][:255],  # Truncate if too long
                            defaults={
                                'city': 'Unknown',
                                'state': 'Unknown', 
                                'country': 'Unknown',
                                'postal_code': '',
                                'is_primary': True
                            }
                        )
                        if loc_created:
                            print(f"  Added location: {location_data[0]}")
            except Exception as e:
                print(f"  Error adding location: {e}")
                
        except Exception as e:
            print(f"Error processing listing {title}: {e}")
            continue

    print("\nMigration completed!")

# Run the migration
migrate_listings()