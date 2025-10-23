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
        admin_user.set_password('your_password_here')  # Set a secure password
        admin_user.save()
        print(f"Created admin user: {admin_user.email}")
    
    # Get category 3
    try:
        category = Category.objects.get(id=3)
        print(f"Found category: {category.name}")
    except Category.DoesNotExist:
        print("Category with ID 3 not found. Creating...")
        category = Category.objects.create(
            id=3,
            name='Migrated Listings',
            slug='migrated-listings',
            description='Listings migrated from WordPress'
        )
        print(f"Created category: {category.name}")
    
    # WordPress database connection
    wp_conn = get_wordpress_connection()
    
    # Get all WordPress listings with images
    with wp_conn.cursor() as cursor:
        cursor.execute("""
            SELECT 
                p.ID,
                p.post_title,
                p.post_content,
                p.post_date,
                p.post_author,
                p.post_status,
                pm_phone.meta_value as phone,
                pm_address.meta_value as address,
                pm_website.meta_value as website,
                pm_email.meta_value as email,
                pm_logo.meta_value as logo_id,
                pm_cover.meta_value as cover_id,
                pm_gallery.meta_value as gallery_ids,
                pm_tagline.meta_value as tagline
            FROM M59jxEQP_posts p
            LEFT JOIN M59jxEQP_postmeta pm_phone ON pm_phone.post_id = p.ID AND pm_phone.meta_key = 'phone'
            LEFT JOIN M59jxEQP_postmeta pm_address ON pm_address.post_id = p.ID AND pm_address.meta_key = 'address'
            LEFT JOIN M59jxEQP_postmeta pm_website ON pm_website.post_id = p.ID AND pm_website.meta_key = 'website'
            LEFT JOIN M59jxEQP_postmeta pm_email ON pm_email.post_id = p.ID AND pm_email.meta_key = 'email'
            LEFT JOIN M59jxEQP_postmeta pm_logo ON pm_logo.post_id = p.ID AND pm_logo.meta_key = '_thumbnail_id'
            LEFT JOIN M59jxEQP_postmeta pm_cover ON pm_cover.post_id = p.ID AND pm_cover.meta_key = 'cover_image'
            LEFT JOIN M59jxEQP_postmeta pm_gallery ON pm_gallery.post_id = p.ID AND pm_gallery.meta_key = 'gallery'
            LEFT JOIN M59jxEQP_postmeta pm_tagline ON pm_tagline.post_id = p.ID AND pm_tagline.meta_key = 'tagline'
            WHERE p.post_type = 'listing' 
            AND p.post_status = 'publish'
            AND (
                pm_logo.meta_value IS NOT NULL 
                OR pm_cover.meta_value IS NOT NULL 
                OR pm_gallery.meta_value IS NOT NULL
            )
        """)
        
        listings = cursor.fetchall()
        print(f"Found {len(listings)} listings with images")
    
    # Process each listing
    for listing_data in listings:
        try:
            wp_id, title, content, post_date, author_id, status, phone, address, website, email, logo_id, cover_id, gallery_ids, tagline = listing_data
            
            print(f"\nProcessing: {title}")
            
            # Create business
            business_name = title
            business_description = content or tagline or f"Business: {title}"
            
            # Create business slug
            from django.utils.text import slugify
            business_slug = slugify(business_name)
            counter = 1
            while Business.objects.filter(slug=business_slug).exists():
                business_slug = f"{slugify(business_name)}-{counter}"
                counter += 1
            
            business = Business.objects.create(
                owner=admin_user,
                name=business_name,
                slug=business_slug,
                description=business_description,
                website=website,
                phone=phone,
                email=email,
                status='active',
                is_verified=True
            )
            
            # Add to category
            business.categories.add(category)
            
            print(f"Created business: {business.name}")
            
            # Create business location if address exists
            if address:
                # Parse address (simple parsing - you might want to improve this)
                address_parts = address.split(',')
                city = address_parts[-2].strip() if len(address_parts) > 1 else 'Unknown'
                country = address_parts[-1].strip() if address_parts else 'Unknown'
                
                BusinessLocation.objects.create(
                    business=business,
                    address=address,
                    city=city,
                    country=country,
                    is_primary=True
                )
                print(f"Added location: {address}")
            
            # Handle images
            image_paths = []
            
            # Logo
            if logo_id:
                logo_path = get_image_path(wp_conn, logo_id)
                if logo_path:
                    image_paths.append(('logo', logo_path, business.logo))
            
            # Cover image
            if cover_id:
                cover_path = get_image_path(wp_conn, cover_id)
                if cover_path:
                    image_paths.append(('cover', cover_path, business.cover_image))
            
            # Gallery images
            if gallery_ids:
                try:
                    import ast
                    gallery_list = ast.literal_eval(gallery_ids)
                    if isinstance(gallery_list, dict):
                        gallery_ids_list = list(gallery_list.keys())
                    else:
                        gallery_ids_list = gallery_ids
                    
                    for img_id in gallery_ids_list[:5]:  # Limit to 5 images
                        img_path = get_image_path(wp_conn, img_id)
                        if img_path:
                            image_paths.append(('gallery', img_path, None))
                except:
                    print(f"Could not parse gallery IDs: {gallery_ids}")
            
            # Copy images
            for img_type, img_path, field in image_paths:
                if img_path and os.path.exists(img_path):
                    try:
                        with open(img_path, 'rb') as f:
                            file_name = os.path.basename(img_path)
                            
                            if img_type == 'logo' and field:
                                business.logo.save(file_name, File(f), save=True)
                                print(f"Added logo: {file_name}")
                            elif img_type == 'cover' and field:
                                business.cover_image.save(file_name, File(f), save=True)
                                print(f"Added cover: {file_name}")
                            elif img_type == 'gallery':
                                # Create business media
                                BusinessMedia.objects.create(
                                    business=business,
                                    media_type='image',
                                    file=File(f, name=file_name),
                                    caption=f"Image for {business.name}"
                                )
                                print(f"Added gallery image: {file_name}")
                    except Exception as e:
                        print(f"Error copying {img_type} image: {e}")
                else:
                    print(f"Image not found: {img_path}")
            
            # Create a product for this business
            product = Product.objects.create(
                category=category,
                business=business,
                name=title,
                description=content or f"Product from {business_name}",
                price=0.00,  # Set default price
                quantity=1,
                unit='piece',
                is_featured=True,
                is_verified=True
            )
            
            print(f"Created product: {product.name}")
            
        except Exception as e:
            print(f"Error processing listing {title}: {e}")
            continue
    
    print(f"\nMigration completed!")

def get_image_path(wp_conn, attachment_id):
    """Get the file path for a WordPress attachment"""
    try:
        with wp_conn.cursor() as cursor:
            cursor.execute("""
                SELECT pm.meta_value 
                FROM M59jxEQP_postmeta pm 
                WHERE pm.post_id = %s AND pm.meta_key = '_wp_attached_file'
            """, [attachment_id])
            
            result = cursor.fetchone()
            if result and result[0]:
                # WordPress uploads path - UPDATED with correct path
                uploads_base = '/home/noticeboardco/public_html/wp-content/uploads'
                full_path = os.path.join(uploads_base, result[0])
                return full_path
    except Exception as e:
        print(f"Error getting image path for {attachment_id}: {e}")
    
    return None

# Run the migration
if __name__ == "__main__":
    migrate_listings()