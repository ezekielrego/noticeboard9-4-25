from django.db import models
from django.db import connections
from django.utils import timezone
from django.conf import settings
import json
import hashlib
import uuid
import os
import requests
from urllib.parse import urlparse
import mimetypes

# Get WordPress table prefix from settings
WP_PREFIX = getattr(settings, 'WORDPRESS_TABLE_PREFIX', 'wp_')


class WordPressImageManager:
    """Manager for WordPress image/attachment operations"""
    
    def __init__(self):
        self.wp_db = connections['default']
    
    def upload_image_from_url(self, image_url, wp_user_id, image_type='gallery'):
        """
        Upload image from URL to WordPress and create attachment
        Returns: {'success': bool, 'attachment_id': int, 'image_url': str, 'error': str}
        """
        try:
            # Download image from URL
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            
            # Get file info
            content_type = response.headers.get('content-type', '')
            file_extension = mimetypes.guess_extension(content_type) or '.jpg'
            
            # Generate filename
            filename = f"{uuid.uuid4()}{file_extension}"
            
            # Get WordPress upload directory info
            upload_dir_info = self.get_upload_directory()
            upload_path = os.path.join(upload_dir_info['basedir'], upload_dir_info['subdir'])
            file_path = os.path.join(upload_path, filename)
            
            # Ensure directory exists
            os.makedirs(upload_path, exist_ok=True)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            # Get file size
            file_size = os.path.getsize(file_path)
            
            # Create WordPress attachment post
            attachment_id = self.create_attachment_post(
                filename=filename,
                file_path=file_path,
                file_size=file_size,
                mime_type=content_type,
                wp_user_id=wp_user_id
            )
            
            # Generate WordPress URL
            wp_url = f"{upload_dir_info['baseurl']}{upload_dir_info['subdir']}/{filename}"
            
            return {
                'success': True,
                'attachment_id': attachment_id,
                'image_url': wp_url,
                'filename': filename,
                'file_size': file_size
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'attachment_id': None,
                'image_url': None
            }
    
    def get_upload_directory(self):
        """Get WordPress upload directory structure"""
        with self.wp_db.cursor() as cursor:
            # Get upload directory from WordPress options
            cursor.execute(f"""
                SELECT option_value FROM {WP_PREFIX}options 
                WHERE option_name = 'upload_path'
            """)
            upload_path = cursor.fetchone()
            
            cursor.execute(f"""
                SELECT option_value FROM {WP_PREFIX}options 
                WHERE option_name = 'upload_url_path'
            """)
            upload_url_path = cursor.fetchone()
            
            # Default WordPress structure
            if not upload_path or not upload_path[0]:
                upload_path = ('wp-content/uploads',)
            if not upload_url_path or not upload_url_path[0]:
                upload_url_path = ('/wp-content/uploads',)
            
            # Generate year/month subdirectory
            now = timezone.now()
            subdir = f"/{now.year}/{now.month:02d}"
            
            return {
                'basedir': upload_path[0],
                'baseurl': upload_url_path[0],
                'subdir': subdir
            }
    
    def create_attachment_post(self, filename, file_path, file_size, mime_type, wp_user_id):
        """Create WordPress attachment post"""
        with self.wp_db.cursor() as cursor:
            # Generate post slug
            slug = filename.replace('.', '-').lower()
            
            # Insert attachment post
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}posts 
                (post_author, post_date, post_date_gmt, post_content, post_title, post_excerpt, 
                 post_status, comment_status, ping_status, post_password, post_name, to_ping, 
                 pinged, post_modified, post_modified_gmt, post_content_filtered, post_parent, 
                 guid, menu_order, post_type, post_mime_type, comment_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, [
                wp_user_id,  # post_author
                timezone.now().strftime('%Y-%m-%d %H:%M:%S'),  # post_date
                timezone.now().strftime('%Y-%m-%d %H:%M:%S'),  # post_date_gmt
                '',  # post_content
                filename,  # post_title
                '',  # post_excerpt
                'inherit',  # post_status
                'open',  # comment_status
                'closed',  # ping_status
                '',  # post_password
                slug,  # post_name
                '',  # to_ping
                '',  # pinged
                timezone.now().strftime('%Y-%m-%d %H:%M:%S'),  # post_modified
                timezone.now().strftime('%Y-%m-%d %H:%M:%S'),  # post_modified_gmt
                '',  # post_content_filtered
                0,  # post_parent
                '',  # guid (will be updated after)
                0,  # menu_order
                'attachment',  # post_type
                mime_type,  # post_mime_type
                0  # comment_count
            ])
            
            attachment_id = cursor.lastrowid
            
            # Update guid with attachment ID
            upload_dir_info = self.get_upload_directory()
            guid_url = f"{upload_dir_info['baseurl']}{upload_dir_info['subdir']}/{filename}"
            cursor.execute(f"""
                UPDATE {WP_PREFIX}posts SET guid = %s WHERE ID = %s
            """, [guid_url, attachment_id])
            
            # Add attachment metadata
            self.add_attachment_metadata(attachment_id, file_path, file_size, mime_type)
            
            return attachment_id
    
    def add_attachment_metadata(self, attachment_id, file_path, file_size, mime_type):
        """Add WordPress attachment metadata"""
        with self.wp_db.cursor() as cursor:
            # Get image dimensions if it's an image
            width = height = 0
            if mime_type.startswith('image/'):
                try:
                    from PIL import Image
                    with Image.open(file_path) as img:
                        width, height = img.size
                except ImportError:
                    # PIL not available, skip dimensions
                    pass
            
            # Add metadata
            metadata = {
                '_wp_attached_file': os.path.basename(file_path),
                '_wp_attachment_metadata': json.dumps({
                    'width': width,
                    'height': height,
                    'file': os.path.basename(file_path),
                    'sizes': {},
                    'image_meta': {}
                })
            }
            
            for meta_key, meta_value in metadata.items():
                cursor.execute(f"""
                    INSERT INTO {WP_PREFIX}postmeta (post_id, meta_key, meta_value)
                    VALUES (%s, %s, %s)
                """, [attachment_id, meta_key, meta_value])
    
    def process_gallery_images(self, gallery_data, wp_user_id):
        """Process gallery images and return attachment IDs"""
        attachment_ids = []
        processed_images = []
        
        for image_data in gallery_data:
            if isinstance(image_data, dict):
                image_url = image_data.get('src') or image_data.get('url')
                if image_url:
                    result = self.upload_image_from_url(image_url, wp_user_id, 'gallery')
                    if result['success']:
                        attachment_ids.append(result['attachment_id'])
                        processed_images.append({
                            'attachment_id': result['attachment_id'],
                            'image_url': result['image_url'],
                            'filename': result['filename']
                        })
            elif isinstance(image_data, str):
                # Direct URL string
                result = self.upload_image_from_url(image_data, wp_user_id, 'gallery')
                if result['success']:
                    attachment_ids.append(result['attachment_id'])
                    processed_images.append({
                        'attachment_id': result['attachment_id'],
                        'image_url': result['image_url'],
                        'filename': result['filename']
                    })
        
        return attachment_ids, processed_images


class WordPressUserManager:
    """Manager for WordPress user operations"""
    
    def __init__(self):
        self.wp_db = connections['default']
    
    def get_or_create_wp_user(self, notice_user):
        """Get or create WordPress user from NoticeUser"""
        with self.wp_db.cursor() as cursor:
            # Check if user exists by email
            cursor.execute(
                f"SELECT ID, user_login, user_email FROM {WP_PREFIX}users WHERE user_email = %s",
                [notice_user.email]
            )
            wp_user = cursor.fetchone()
            
            if wp_user:
                # Update user info if needed
                self.update_wp_user_info(wp_user[0], notice_user)
                return wp_user[0]  # Return WordPress user ID
            
            # Create new WordPress user
            wp_user_id = self.create_wp_user(notice_user)
            return wp_user_id
    
    def update_wp_user_info(self, wp_user_id, notice_user):
        """Update WordPress user info from NoticeUser"""
        with self.wp_db.cursor() as cursor:
            # Update display name if different
            cursor.execute(
                f"UPDATE {WP_PREFIX}users SET display_name = %s WHERE ID = %s",
                [notice_user.display_name, wp_user_id]
            )
            
            # Update user meta for additional info
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}usermeta (user_id, meta_key, meta_value) 
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value)
            """, [wp_user_id, 'noticeapp_user_id', notice_user.id])
            
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}usermeta (user_id, meta_key, meta_value) 
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value)
            """, [wp_user_id, 'noticeapp_photo_url', notice_user.photo_url or ''])
    
    def create_wp_user(self, notice_user):
        """Create a new WordPress user"""
        with self.wp_db.cursor() as cursor:
            # Generate WordPress username from email
            username = notice_user.email.split('@')[0]
            # Ensure username is unique
            base_username = username
            counter = 1
            while True:
                cursor.execute(f"SELECT ID FROM {WP_PREFIX}users WHERE user_login = %s", [username])
                if not cursor.fetchone():
                    break
                username = f"{base_username}{counter}"
                counter += 1
            
            # Create user_login from display_name if available
            user_login = username
            user_nicename = notice_user.display_name.lower().replace(' ', '-')
            
            # Insert into wp_users
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}users 
                (user_login, user_pass, user_nicename, user_email, user_url, user_registered, user_activation_key, user_status, display_name)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, [
                user_login,
                notice_user.password_hash,  # Use existing password hash
                user_nicename,
                notice_user.email,
                '',  # user_url
                timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                '',  # user_activation_key
                0,   # user_status
                notice_user.display_name
            ])
            
            wp_user_id = cursor.lastrowid
            
            # Set default user capabilities
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}usermeta (user_id, meta_key, meta_value)
                VALUES (%s, %s, %s)
            """, [wp_user_id, 'wp_capabilities', 'a:1:{s:10:"subscriber";b:1;}'])
            
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}usermeta (user_id, meta_key, meta_value)
                VALUES (%s, %s, %s)
            """, [wp_user_id, 'wp_user_level', '0'])
            
            return wp_user_id


class WordPressListingManager:
    """Manager for WordPress listing operations"""
    
    def __init__(self):
        self.wp_db = connections['default']
        self.image_manager = WordPressImageManager()
    
    def create_listing(self, listing_data, wp_user_id):
        """Create a new listing in WordPress database"""
        with self.wp_db.cursor() as cursor:
            # Process images first
            processed_images = self.process_listing_images(listing_data, wp_user_id)
            
            # Insert into wp_posts
            post_id = self.create_wp_post(listing_data, wp_user_id)
            
            # Insert custom fields into wp_postmeta (with processed image data)
            self.create_post_meta(post_id, listing_data, processed_images)
            
            # Set categories and tags
            self.set_taxonomies(post_id, listing_data)
            
            return post_id
    
    def process_listing_images(self, listing_data, wp_user_id):
        """Process all images for the listing"""
        processed_images = {
            'cover_image': None,
            'logo': None,
            'gallery': []
        }
        
        # Process cover image
        cover_image_url = listing_data.get('cover_image')
        if cover_image_url:
            result = self.image_manager.upload_image_from_url(cover_image_url, wp_user_id, 'cover')
            if result['success']:
                processed_images['cover_image'] = {
                    'attachment_id': result['attachment_id'],
                    'image_url': result['image_url']
                }
        
        # Process logo
        logo_url = listing_data.get('logo')
        if logo_url:
            result = self.image_manager.upload_image_from_url(logo_url, wp_user_id, 'logo')
            if result['success']:
                processed_images['logo'] = {
                    'attachment_id': result['attachment_id'],
                    'image_url': result['image_url']
                }
        
        # Process gallery images
        gallery_data = listing_data.get('gallery', [])
        if gallery_data:
            attachment_ids, processed_gallery = self.image_manager.process_gallery_images(gallery_data, wp_user_id)
            processed_images['gallery'] = processed_gallery
        
        return processed_images
    
    def create_wp_post(self, listing_data, wp_user_id):
        """Create WordPress post"""
        with self.wp_db.cursor() as cursor:
            now = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
            
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}posts 
                (post_author, post_date, post_date_gmt, post_content, post_title, post_excerpt, post_status, comment_status, ping_status, post_password, post_name, to_ping, pinged, post_modified, post_modified_gmt, post_content_filtered, post_parent, guid, menu_order, post_type, post_mime_type, comment_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, [
                wp_user_id,  # post_author
                now,         # post_date
                now,         # post_date_gmt
                listing_data.get('description', ''),  # post_content
                listing_data.get('title', ''),        # post_title
                listing_data.get('tagline', ''),      # post_excerpt
                'publish',   # post_status
                'open',      # comment_status
                'open',      # ping_status
                '',          # post_password
                self.generate_post_slug(listing_data.get('title', '')),  # post_name
                '',          # to_ping
                '',          # pinged
                now,         # post_modified
                now,         # post_modified_gmt
                '',          # post_content_filtered
                0,           # post_parent
                f"http://localhost/?p={cursor.lastrowid}",  # guid (will be updated)
                0,           # menu_order
                listing_data.get('post_type', 'listing'),  # post_type
                '',          # post_mime_type
                0            # comment_count
            ])
            
            post_id = cursor.lastrowid
            
            # Update guid with correct URL
            cursor.execute(f"""
                UPDATE {WP_PREFIX}posts SET guid = %s WHERE ID = %s
            """, [f"http://localhost/?p={post_id}", post_id])
            
            return post_id
    
    def create_post_meta(self, post_id, listing_data, processed_images=None):
        """Create post meta fields"""
        with self.wp_db.cursor() as cursor:
            # Use processed images if available, otherwise use original data
            cover_image_url = ''
            cover_image_id = ''
            logo_url = ''
            logo_id = ''
            gallery_data = listing_data.get('gallery', [])
            
            if processed_images:
                if processed_images.get('cover_image'):
                    cover_image_url = processed_images['cover_image']['image_url']
                    cover_image_id = str(processed_images['cover_image']['attachment_id'])
                
                if processed_images.get('logo'):
                    logo_url = processed_images['logo']['image_url']
                    logo_id = str(processed_images['logo']['attachment_id'])
                
                # Use processed gallery data
                if processed_images.get('gallery'):
                    gallery_data = processed_images['gallery']
            
            meta_fields = {
                'phone': listing_data.get('phone', ''),
                'email': listing_data.get('email', ''),
                'website': listing_data.get('website', ''),
                'tagline': listing_data.get('tagline', ''),
                'lat': listing_data.get('lat', ''),
                'lng': listing_data.get('lng', ''),
                'address': listing_data.get('address', ''),
                'timezone': listing_data.get('timezone', ''),
                'price_range': listing_data.get('price_range', ''),
                'price_range_desc': listing_data.get('price_range_desc', ''),
                'minimum_price': listing_data.get('minimum_price', ''),
                'maximum_price': listing_data.get('maximum_price', ''),
                'social_networks': json.dumps(listing_data.get('social_networks', {})),
                'business_hours': json.dumps(listing_data.get('business_hours', {})),
                'gallery': json.dumps(gallery_data),
                'video_srcs': json.dumps(listing_data.get('videos', [])),
                'cover_image': cover_image_url,
                'cover_image_id': cover_image_id,
                'logo': logo_url,
                'logo_id': logo_id,
                'custom_sections': json.dumps(listing_data.get('custom_sections', {})),
                'wilcity_belongs_to': listing_data.get('plan_id', 1),  # Default plan
                'claim_status': 'claimed',
                'count_viewed': 0,
                'count_favorites': 0,
                'count_shared': 0,
            }
            
            for meta_key, meta_value in meta_fields.items():
                if meta_value:  # Only insert non-empty values
                    cursor.execute(f"""
                        INSERT INTO {WP_PREFIX}postmeta (post_id, meta_key, meta_value)
                        VALUES (%s, %s, %s)
                    """, [post_id, meta_key, str(meta_value)])
    
    def set_taxonomies(self, post_id, listing_data):
        """Set categories and tags for the listing"""
        with self.wp_db.cursor() as cursor:
            # Handle categories
            categories = listing_data.get('categories', [])
            for category_id in categories:
                cursor.execute(f"""
                    INSERT INTO {WP_PREFIX}term_relationships (object_id, term_taxonomy_id, term_order)
                    VALUES (%s, %s, 0)
                """, [post_id, category_id])
            
            # Handle tags
            tags = listing_data.get('tags', [])
            for tag_id in tags:
                cursor.execute(f"""
                    INSERT INTO {WP_PREFIX}term_relationships (object_id, term_taxonomy_id, term_order)
                    VALUES (%s, %s, 0)
                """, [post_id, tag_id])
    
    def generate_post_slug(self, title):
        """Generate WordPress post slug from title"""
        if not title:
            return str(uuid.uuid4())[:8]
        
        # Convert to lowercase and replace spaces with hyphens
        slug = title.lower().replace(' ', '-')
        # Remove special characters
        import re
        slug = re.sub(r'[^a-z0-9\-]', '', slug)
        # Remove multiple hyphens
        slug = re.sub(r'-+', '-', slug)
        # Remove leading/trailing hyphens
        slug = slug.strip('-')
        
        return slug[:50]  # Limit length


class WordPressTaxonomyManager:
    """Manager for WordPress taxonomy operations"""
    
    def __init__(self):
        self.wp_db = connections['default']
    
    def get_categories(self, post_type='listing'):
        """Get all categories for a post type"""
        with self.wp_db.cursor() as cursor:
            cursor.execute(f"""
                SELECT t.term_id, t.name, t.slug, tt.description
                FROM {WP_PREFIX}terms t
                INNER JOIN {WP_PREFIX}term_taxonomy tt ON t.term_id = tt.term_id
                WHERE tt.taxonomy = %s AND tt.parent = 0
                ORDER BY t.name
            """, [f'listing_cat'])
            
            categories = []
            for row in cursor.fetchall():
                categories.append({
                    'id': row[0],
                    'name': row[1],
                    'slug': row[2],
                    'description': row[3]
                })
            return categories
    
    def get_tags(self, post_type='listing'):
        """Get all tags for a post type"""
        with self.wp_db.cursor() as cursor:
            cursor.execute(f"""
                SELECT t.term_id, t.name, t.slug, tt.description
                FROM {WP_PREFIX}terms t
                INNER JOIN {WP_PREFIX}term_taxonomy tt ON t.term_id = tt.term_id
                WHERE tt.taxonomy = %s
                ORDER BY t.name
            """, [f'listing_tag'])
            
            tags = []
            for row in cursor.fetchall():
                tags.append({
                    'id': row[0],
                    'name': row[1],
                    'slug': row[2],
                    'description': row[3]
                })
            return tags
    
    def create_category(self, name, slug=None, description=''):
        """Create a new category"""
        if not slug:
            slug = name.lower().replace(' ', '-')
        
        with self.wp_db.cursor() as cursor:
            # Check if category exists
            cursor.execute(
                f"SELECT term_id FROM {WP_PREFIX}terms WHERE slug = %s",
                [slug]
            )
            existing = cursor.fetchone()
            if existing:
                return existing[0]
            
            # Create term
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}terms (name, slug) VALUES (%s, %s)
            """, [name, slug])
            
            term_id = cursor.lastrowid
            
            # Create taxonomy
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}term_taxonomy (term_id, taxonomy, description, parent, count)
                VALUES (%s, %s, %s, %s, %s)
            """, [term_id, 'listing_cat', description, 0, 0])
            
            return term_id
    
    def create_tag(self, name, slug=None, description=''):
        """Create a new tag"""
        if not slug:
            slug = name.lower().replace(' ', '-')
        
        with self.wp_db.cursor() as cursor:
            # Check if tag exists
            cursor.execute(
                f"SELECT term_id FROM {WP_PREFIX}terms WHERE slug = %s",
                [slug]
            )
            existing = cursor.fetchone()
            if existing:
                return existing[0]
            
            # Create term
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}terms (name, slug) VALUES (%s, %s)
            """, [name, slug])
            
            term_id = cursor.lastrowid
            
            # Create taxonomy
            cursor.execute(f"""
                INSERT INTO {WP_PREFIX}term_taxonomy (term_id, taxonomy, description, parent, count)
                VALUES (%s, %s, %s, %s, %s)
            """, [term_id, 'listing_tag', description, 0, 0])
            
            return term_id


class WordPressIntegrationService:
    """Main service for WordPress integration"""
    
    def __init__(self):
        self.user_manager = WordPressUserManager()
        self.listing_manager = WordPressListingManager()
        self.taxonomy_manager = WordPressTaxonomyManager()
    
    def create_listing_from_noticeapp(self, notice_user, listing_data):
        """Create a listing in WordPress from NoticeApp data"""
        try:
            # Get or create WordPress user
            wp_user_id = self.user_manager.get_or_create_wp_user(notice_user)
            
            # Create the listing
            wp_listing_id = self.listing_manager.create_listing(listing_data, wp_user_id)
            
            return {
                'success': True,
                'wp_listing_id': wp_listing_id,
                'wp_user_id': wp_user_id,
                'message': 'Listing created successfully in WordPress'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to create listing in WordPress'
            }
    
    def update_listing_from_noticeapp(self, wp_listing_id, listing_data):
        """Update an existing WordPress listing"""
        try:
            with self.listing_manager.wp_db.cursor() as cursor:
                # Update wp_posts
                cursor.execute(f"""
                    UPDATE {WP_PREFIX}posts 
                    SET post_title = %s, post_content = %s, post_excerpt = %s, post_modified = %s, post_modified_gmt = %s
                    WHERE ID = %s
                """, [
                    listing_data.get('title', ''),
                    listing_data.get('description', ''),
                    listing_data.get('tagline', ''),
                    timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                    timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
                    wp_listing_id
                ])
                
                # Update post meta
                self.listing_manager.create_post_meta(wp_listing_id, listing_data)
                
                return {
                    'success': True,
                    'wp_listing_id': wp_listing_id,
                    'message': 'Listing updated successfully in WordPress'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to update listing in WordPress'
            }
    
    def get_listing_from_wordpress(self, wp_listing_id):
        """Get listing data from WordPress"""
        try:
            with self.listing_manager.wp_db.cursor() as cursor:
                # Get post data
                cursor.execute(f"""
                    SELECT p.ID, p.post_title, p.post_content, p.post_excerpt, p.post_status, p.post_type, p.post_author, p.post_date
                    FROM {WP_PREFIX}posts p WHERE p.ID = %s
                """, [wp_listing_id])
                
                post_data = cursor.fetchone()
                if not post_data:
                    return None
                
                # Get meta data
                cursor.execute(f"""
                    SELECT meta_key, meta_value FROM {WP_PREFIX}postmeta WHERE post_id = %s
                """, [wp_listing_id])
                
                meta_data = dict(cursor.fetchall())
                
                return {
                    'wp_listing_id': post_data[0],
                    'title': post_data[1],
                    'description': post_data[2],
                    'tagline': post_data[3],
                    'status': post_data[4],
                    'post_type': post_data[5],
                    'author_id': post_data[6],
                    'created_at': post_data[7],
                    'meta': meta_data
                }
                
        except Exception as e:
            return None
                }

        

        # Process logo

        logo_url = listing_data.get('logo')

        if logo_url:

            result = self.image_manager.upload_image_from_url(logo_url, wp_user_id, 'logo')

            if result['success']:

                processed_images['logo'] = {

                    'attachment_id': result['attachment_id'],

                    'image_url': result['image_url']

                }

        

        # Process gallery images

        gallery_data = listing_data.get('gallery', [])

        if gallery_data:

            attachment_ids, processed_gallery = self.image_manager.process_gallery_images(gallery_data, wp_user_id)

            processed_images['gallery'] = processed_gallery

        

        return processed_images

    

    def create_wp_post(self, listing_data, wp_user_id):

        """Create WordPress post"""

        with self.wp_db.cursor() as cursor:

            now = timezone.now().strftime('%Y-%m-%d %H:%M:%S')

            

            cursor.execute(f"""

                INSERT INTO {WP_PREFIX}posts 

                (post_author, post_date, post_date_gmt, post_content, post_title, post_excerpt, post_status, comment_status, ping_status, post_password, post_name, to_ping, pinged, post_modified, post_modified_gmt, post_content_filtered, post_parent, guid, menu_order, post_type, post_mime_type, comment_count)

                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)

            """, [

                wp_user_id,  # post_author

                now,         # post_date

                now,         # post_date_gmt

                listing_data.get('description', ''),  # post_content

                listing_data.get('title', ''),        # post_title

                listing_data.get('tagline', ''),      # post_excerpt

                'publish',   # post_status

                'open',      # comment_status

                'open',      # ping_status

                '',          # post_password

                self.generate_post_slug(listing_data.get('title', '')),  # post_name

                '',          # to_ping

                '',          # pinged

                now,         # post_modified

                now,         # post_modified_gmt

                '',          # post_content_filtered

                0,           # post_parent

                f"http://localhost/?p={cursor.lastrowid}",  # guid (will be updated)

                0,           # menu_order

                listing_data.get('post_type', 'listing'),  # post_type

                '',          # post_mime_type

                0            # comment_count

            ])

            

            post_id = cursor.lastrowid

            

            # Update guid with correct URL

            cursor.execute(f"""

                UPDATE {WP_PREFIX}posts SET guid = %s WHERE ID = %s

            """, [f"http://localhost/?p={post_id}", post_id])

            

            return post_id

    

    def create_post_meta(self, post_id, listing_data, processed_images=None):

        """Create post meta fields"""

        with self.wp_db.cursor() as cursor:

            # Use processed images if available, otherwise use original data

            cover_image_url = ''

            cover_image_id = ''

            logo_url = ''

            logo_id = ''

            gallery_data = listing_data.get('gallery', [])

            

            if processed_images:

                if processed_images.get('cover_image'):

                    cover_image_url = processed_images['cover_image']['image_url']

                    cover_image_id = str(processed_images['cover_image']['attachment_id'])

                

                if processed_images.get('logo'):

                    logo_url = processed_images['logo']['image_url']

                    logo_id = str(processed_images['logo']['attachment_id'])

                

                # Use processed gallery data

                if processed_images.get('gallery'):

                    gallery_data = processed_images['gallery']

            

            meta_fields = {

                'phone': listing_data.get('phone', ''),

                'email': listing_data.get('email', ''),

                'website': listing_data.get('website', ''),

                'tagline': listing_data.get('tagline', ''),

                'lat': listing_data.get('lat', ''),

                'lng': listing_data.get('lng', ''),

                'address': listing_data.get('address', ''),

                'timezone': listing_data.get('timezone', ''),

                'price_range': listing_data.get('price_range', ''),

                'price_range_desc': listing_data.get('price_range_desc', ''),

                'minimum_price': listing_data.get('minimum_price', ''),

                'maximum_price': listing_data.get('maximum_price', ''),

                'social_networks': json.dumps(listing_data.get('social_networks', {})),

                'business_hours': json.dumps(listing_data.get('business_hours', {})),

                'gallery': json.dumps(gallery_data),

                'video_srcs': json.dumps(listing_data.get('videos', [])),

                'cover_image': cover_image_url,

                'cover_image_id': cover_image_id,

                'logo': logo_url,

                'logo_id': logo_id,

                'custom_sections': json.dumps(listing_data.get('custom_sections', {})),

                'wilcity_belongs_to': listing_data.get('plan_id', 1),  # Default plan

                'claim_status': 'claimed',

                'count_viewed': 0,

                'count_favorites': 0,

                'count_shared': 0,

            }

            

            for meta_key, meta_value in meta_fields.items():

                if meta_value:  # Only insert non-empty values

                    cursor.execute(f"""

                        INSERT INTO {WP_PREFIX}postmeta (post_id, meta_key, meta_value)

                        VALUES (%s, %s, %s)

                    """, [post_id, meta_key, str(meta_value)])

    

    def set_taxonomies(self, post_id, listing_data):

        """Set categories and tags for the listing"""

        with self.wp_db.cursor() as cursor:

            # Handle categories

            categories = listing_data.get('categories', [])

            for category_id in categories:

                cursor.execute(f"""

                    INSERT INTO {WP_PREFIX}term_relationships (object_id, term_taxonomy_id, term_order)

                    VALUES (%s, %s, 0)

                """, [post_id, category_id])

            

            # Handle tags

            tags = listing_data.get('tags', [])

            for tag_id in tags:

                cursor.execute(f"""

                    INSERT INTO {WP_PREFIX}term_relationships (object_id, term_taxonomy_id, term_order)

                    VALUES (%s, %s, 0)

                """, [post_id, tag_id])

    

    def generate_post_slug(self, title):

        """Generate WordPress post slug from title"""

        if not title:

            return str(uuid.uuid4())[:8]

        

        # Convert to lowercase and replace spaces with hyphens

        slug = title.lower().replace(' ', '-')

        # Remove special characters

        import re

        slug = re.sub(r'[^a-z0-9\-]', '', slug)

        # Remove multiple hyphens

        slug = re.sub(r'-+', '-', slug)

        # Remove leading/trailing hyphens

        slug = slug.strip('-')

        

        return slug[:50]  # Limit length





class WordPressTaxonomyManager:

    """Manager for WordPress taxonomy operations"""

    

    def __init__(self):

        self.wp_db = connections['wordpress']
    
    

    def get_categories(self, post_type='listing'):

        """Get all categories for a post type"""

        with self.wp_db.cursor() as cursor:

            cursor.execute(f"""

                SELECT t.term_id, t.name, t.slug, tt.description

                FROM {WP_PREFIX}terms t

                INNER JOIN {WP_PREFIX}term_taxonomy tt ON t.term_id = tt.term_id

                WHERE tt.taxonomy = %s AND tt.parent = 0

                ORDER BY t.name

            """, [f'listing_cat'])

            
            
            categories = []

            for row in cursor.fetchall():

                categories.append({

                    'id': row[0],

                    'name': row[1],

                    'slug': row[2],

                    'description': row[3]

                })

            return categories
    
    

    def get_tags(self, post_type='listing'):

        """Get all tags for a post type"""

        with self.wp_db.cursor() as cursor:

            cursor.execute(f"""

                SELECT t.term_id, t.name, t.slug, tt.description

                FROM {WP_PREFIX}terms t

                INNER JOIN {WP_PREFIX}term_taxonomy tt ON t.term_id = tt.term_id

                WHERE tt.taxonomy = %s

                ORDER BY t.name

            """, [f'listing_tag'])

            
            
            tags = []

            for row in cursor.fetchall():

                tags.append({

                    'id': row[0],

                    'name': row[1],

                    'slug': row[2],

                    'description': row[3]

                })

            return tags
    
    

    def create_category(self, name, slug=None, description=''):

        """Create a new category"""

        if not slug:

            slug = name.lower().replace(' ', '-')
        
        

        with self.wp_db.cursor() as cursor:

            # Check if category exists

            cursor.execute(

                f"SELECT term_id FROM {WP_PREFIX}terms WHERE slug = %s",

                [slug]

            )

            existing = cursor.fetchone()

            if existing:

                return existing[0]
            
            

            # Create term

            cursor.execute(f"""

                INSERT INTO {WP_PREFIX}terms (name, slug) VALUES (%s, %s)

            """, [name, slug])

            
            
            term_id = cursor.lastrowid

            
            
            # Create taxonomy

            cursor.execute(f"""

                INSERT INTO {WP_PREFIX}term_taxonomy (term_id, taxonomy, description, parent, count)

                VALUES (%s, %s, %s, %s, %s)

            """, [term_id, 'listing_cat', description, 0, 0])

            
            
            return term_id
    
    

    def create_tag(self, name, slug=None, description=''):

        """Create a new tag"""

        if not slug:

            slug = name.lower().replace(' ', '-')
        
        

        with self.wp_db.cursor() as cursor:

            # Check if tag exists

            cursor.execute(

                f"SELECT term_id FROM {WP_PREFIX}terms WHERE slug = %s",

                [slug]

            )

            existing = cursor.fetchone()

            if existing:

                return existing[0]
            
            

            # Create term

            cursor.execute(f"""

                INSERT INTO {WP_PREFIX}terms (name, slug) VALUES (%s, %s)

            """, [name, slug])

            
            
            term_id = cursor.lastrowid

            
            
            # Create taxonomy

            cursor.execute(f"""

                INSERT INTO {WP_PREFIX}term_taxonomy (term_id, taxonomy, description, parent, count)

                VALUES (%s, %s, %s, %s, %s)

            """, [term_id, 'listing_tag', description, 0, 0])

            
            
            return term_id





class WordPressIntegrationService:

    """Main service for WordPress integration"""

    
    
    def __init__(self):

        self.user_manager = WordPressUserManager()

        self.listing_manager = WordPressListingManager()

        self.taxonomy_manager = WordPressTaxonomyManager()
    
    

    def create_listing_from_noticeapp(self, notice_user, listing_data):

        """Create a listing in WordPress from NoticeApp data"""

        try:

            # Get or create WordPress user

            wp_user_id = self.user_manager.get_or_create_wp_user(notice_user)

            
            
            # Create the listing

            wp_listing_id = self.listing_manager.create_listing(listing_data, wp_user_id)

            
            
            return {

                'success': True,

                'wp_listing_id': wp_listing_id,

                'wp_user_id': wp_user_id,

                'message': 'Listing created successfully in WordPress'

            }
            
            

        except Exception as e:

            return {

                'success': False,

                'error': str(e),

                'message': 'Failed to create listing in WordPress'

            }
    
    

    def update_listing_from_noticeapp(self, wp_listing_id, listing_data):

        """Update an existing WordPress listing"""

        try:

            with self.listing_manager.wp_db.cursor() as cursor:

                # Update wp_posts

                cursor.execute(f"""

                    UPDATE {WP_PREFIX}posts 

                    SET post_title = %s, post_content = %s, post_excerpt = %s, post_modified = %s, post_modified_gmt = %s

                    WHERE ID = %s

                """, [

                    listing_data.get('title', ''),

                    listing_data.get('description', ''),

                    listing_data.get('tagline', ''),

                    timezone.now().strftime('%Y-%m-%d %H:%M:%S'),

                    timezone.now().strftime('%Y-%m-%d %H:%M:%S'),

                    wp_listing_id

                ])

                
                
                # Update post meta

                self.listing_manager.create_post_meta(wp_listing_id, listing_data)

                
                
                return {

                    'success': True,

                    'wp_listing_id': wp_listing_id,

                    'message': 'Listing updated successfully in WordPress'

                }
                
                

        except Exception as e:

            return {

                'success': False,

                'error': str(e),

                'message': 'Failed to update listing in WordPress'

            }
    
    

    def get_listing_from_wordpress(self, wp_listing_id):

        """Get listing data from WordPress"""

        try:

            with self.listing_manager.wp_db.cursor() as cursor:

                # Get post data

                cursor.execute(f"""

                    SELECT p.ID, p.post_title, p.post_content, p.post_excerpt, p.post_status, p.post_type, p.post_author, p.post_date

                    FROM {WP_PREFIX}posts p WHERE p.ID = %s

                """, [wp_listing_id])

                
                
                post_data = cursor.fetchone()

                if not post_data:

                    return None
                
                

                # Get meta data

                cursor.execute(f"""

                    SELECT meta_key, meta_value FROM {WP_PREFIX}postmeta WHERE post_id = %s

                """, [wp_listing_id])

                
                
                meta_data = dict(cursor.fetchall())

                
                
                return {

                    'wp_listing_id': post_data[0],

                    'title': post_data[1],

                    'description': post_data[2],

                    'tagline': post_data[3],

                    'status': post_data[4],

                    'post_type': post_data[5],

                    'author_id': post_data[6],

                    'created_at': post_data[7],

                    'meta': meta_data

                }
                
                

        except Exception as e:

            return None
