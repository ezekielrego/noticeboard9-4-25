# WordPress Integration API Documentation

## Overview
This Django API workaround bypasses WilCity's endpoints and directly inserts listings into the WordPress database using the same credentials. It integrates with your existing NoticeApp to create listings that are compatible with the WilCity theme.

## Database Configuration
The API uses the WordPress database configuration from your Django settings:

```python
DATABASES = {
    'wordpress': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'noticeboardco_maxi',
        'USER': 'noticeboardco_maxi',
        'PASSWORD': 'D.uA15d%u*[p',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    }
}
```

## API Endpoints

### 1. Upload Image (Authenticated)
**POST** `/api/wordpress/upload-image/`

**Headers:**
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Request Body:**
```json
{
    "image_url": "https://example.com/image.jpg",
    "image_type": "cover_image|logo|gallery"
}
```

**Response:**
```json
{
    "success": true,
    "attachment_id": 12345,
    "image_url": "https://noticeboard.co.zw/wp-content/uploads/2024/01/image.jpg",
    "filename": "image.jpg",
    "file_size": 1024000,
    "message": "Image uploaded successfully"
}
```

**Description:** Uploads an image from a URL to WordPress and creates an attachment. Returns the WordPress attachment ID and URL that can be used in listing creation.

---

### 2. Create WordPress Listing (Authenticated)
**POST** `/api/wordpress/create/`

**Headers:**
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Request Body:**
```json
{
    "title": "My Business Listing",
    "description": "Full description of the business",
    "tagline": "Short tagline",
    "phone": "+263 77 123 4567",
    "email": "contact@business.co.zw",
    "website": "https://business.co.zw",
    "address": "123 Main Street, Harare, Zimbabwe",
    "lat": "-17.8292",
    "lng": "31.0522",
    "price_range": "$$",
    "price_range_desc": "Moderate",
    "minimum_price": "10",
    "maximum_price": "100",
    "social_networks": {
        "facebook": "https://facebook.com/business",
        "twitter": "https://twitter.com/business",
        "instagram": "https://instagram.com/business"
    },
    "gallery": [
        {
            "src": "https://example.com/image1.jpg",
            "id": "123",
            "fileName": "image1.jpg"
        }
    ],
    "videos": [
        {
            "src": "https://youtube.com/watch?v=abc123",
            "name": "Business Video"
        }
    ],
    "categories": [1, 2],
    "tags": [3, 4],
    "post_type": "listing",
    "plan_id": 1,
    "cover_image": "https://example.com/cover.jpg",
    "cover_image_id": "456",
    "logo": "https://example.com/logo.jpg",
    "logo_id": "789",
    "custom_sections": {
        "custom_field_1": "Custom value 1",
        "custom_field_2": "Custom value 2"
    },
    "business_hours": {
        "monday": {
            "firstOpenHour": "09:00",
            "firstCloseHour": "17:00",
            "secondOpenHour": "",
            "secondCloseHour": ""
        },
        "tuesday": {
            "firstOpenHour": "09:00",
            "firstCloseHour": "17:00",
            "secondOpenHour": "",
            "secondCloseHour": ""
        }
    }
}
```

**Response:**
```json
{
    "success": true,
    "wp_listing_id": 12345,
    "wp_user_id": 67,
    "notice_listing_id": 89,
    "message": "Listing created successfully",
    "data": {
        "title": "My Business Listing",
        "post_type": "listing",
        "status": "publish"
    }
}
```

**Description:** Creates a new listing in WordPress database. Images are automatically uploaded from URLs and processed into WordPress attachments. The API handles:
- Cover image upload and attachment creation
- Logo upload and attachment creation  
- Gallery images upload and attachment creation
- All images are stored in WordPress uploads directory with proper metadata
- Returns both WordPress listing ID and processed image information

---

### 3. Update WordPress Listing (Authenticated)
**PUT** `/api/wordpress/update/{wp_listing_id}/`

**Headers:**
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Request Body:** Same as create endpoint

**Response:**
```json
{
    "success": true,
    "wp_listing_id": 12345,
    "message": "Listing updated successfully"
}
```

### 3. Get WordPress Listing (Authenticated)
**GET** `/api/wordpress/get/{wp_listing_id}/`

**Headers:**
```
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
    "success": true,
    "data": {
        "wp_listing_id": 12345,
        "title": "My Business Listing",
        "description": "Full description",
        "tagline": "Short tagline",
        "status": "publish",
        "post_type": "listing",
        "author_id": 67,
        "created_at": "2024-01-15 10:30:00",
        "meta": {
            "phone": "+263 77 123 4567",
            "email": "contact@business.co.zw",
            "website": "https://business.co.zw",
            "address": "123 Main Street, Harare, Zimbabwe",
            "lat": "-17.8292",
            "lng": "31.0522"
        }
    }
}
```

### 4. Sync NoticeApp to WordPress (Authenticated)
**POST** `/api/wordpress/sync/`

**Headers:**
```
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
    "success": true,
    "synced_count": 25,
    "total_processed": 30,
    "errors": [],
    "message": "Successfully synced 25 listings to WordPress"
}
```

### 5. External API - Create Listing (API Key Authentication)
**POST** `/api/wordpress/external/create/`

**Headers:**
```
X-API-Key: your-secret-api-key
Content-Type: application/json
```

**Request Body:**
```json
{
    "email": "user@example.com",
    "display_name": "User Name",
    "title": "External Listing",
    "description": "Description from external system",
    "tagline": "External tagline",
    "phone": "+263 77 123 4567",
    "website": "https://external.com",
    "address": "External Address",
    "post_type": "listing"
}
```

**Response:**
```json
{
    "success": true,
    "wp_listing_id": 12346,
    "wp_user_id": 68,
    "notice_listing_id": 90,
    "message": "Listing created successfully via external API"
}
```

## Database Field Mapping

### WordPress Posts Table (wp_posts)
| Field | Source | Description |
|-------|--------|-------------|
| ID | Auto-generated | WordPress post ID |
| post_author | wp_user_id | WordPress user ID |
| post_title | title | Listing title |
| post_content | description | Full description |
| post_excerpt | tagline | Short tagline |
| post_status | 'publish' | Always published |
| post_type | post_type | 'listing' or custom type |
| post_date | Current timestamp | Creation date |
| post_modified | Current timestamp | Last modified date |

### WordPress Post Meta Table (wp_postmeta)
| Meta Key | Source | Description |
|----------|--------|-------------|
| phone | phone | Contact phone |
| email | email | Contact email |
| website | website | Website URL |
| tagline | tagline | Short description |
| lat | lat | Latitude |
| lng | lng | Longitude |
| address | address | Full address |
| timezone | Auto-detected | Timezone based on coordinates |
| price_range | price_range | Price range symbol |
| price_range_desc | price_range_desc | Price range description |
| minimum_price | minimum_price | Minimum price |
| maximum_price | maximum_price | Maximum price |
| social_networks | social_networks | JSON of social media links |
| business_hours | business_hours | JSON of business hours |
| gallery | gallery | JSON of gallery images |
| video_srcs | videos | JSON of video URLs |
| cover_image | cover_image | Cover image URL |
| cover_image_id | cover_image_id | Cover image attachment ID |
| logo | logo | Logo image URL |
| logo_id | logo_id | Logo attachment ID |
| custom_sections | custom_sections | JSON of custom fields |
| wilcity_belongs_to | plan_id | Plan ID (default: 1) |
| claim_status | 'claimed' | Always claimed |
| count_viewed | 0 | Initial view count |
| count_favorites | 0 | Initial favorites count |
| count_shared | 0 | Initial shares count |

### WordPress Users Table (wp_users)
| Field | Source | Description |
|-------|--------|-------------|
| ID | Auto-generated | WordPress user ID |
| user_login | Generated from email | Username |
| user_pass | password_hash | Password hash from NoticeUser |
| user_nicename | display_name | URL-friendly name |
| user_email | email | Email address |
| display_name | display_name | Display name |
| user_registered | Current timestamp | Registration date |

## User Management

### NoticeApp to WordPress User Mapping
1. **Email-based lookup**: Check if WordPress user exists with same email
2. **Create if not found**: Create new WordPress user with NoticeUser data
3. **Username generation**: Generate unique username from email
4. **Default capabilities**: Set as 'subscriber' role
5. **Password sync**: Use existing password hash from NoticeUser

### User Creation Process
```python
# 1. Check existing user
wp_user = get_wp_user_by_email(notice_user.email)

# 2. Create if not found
if not wp_user:
    wp_user_id = create_wp_user(
        username=generate_username(notice_user.email),
        email=notice_user.email,
        password_hash=notice_user.password_hash,
        display_name=notice_user.display_name
    )
    
    # Set default capabilities
    set_user_capabilities(wp_user_id, 'subscriber')
```

## Error Handling

### Common Error Responses
```json
{
    "success": false,
    "error": "Error description",
    "message": "Human-readable error message"
}
```

### Error Types
- **400 Bad Request**: Missing required fields, invalid data
- **401 Unauthorized**: Invalid API key or authentication token
- **404 Not Found**: WordPress listing or user not found
- **500 Internal Server Error**: Database connection issues, server errors

## Security Considerations

### Authentication Methods
1. **JWT Token**: For authenticated NoticeApp users
2. **API Key**: For external system integration
3. **CSRF Protection**: Enabled for Django views

### Data Validation
- Required field validation
- Data type validation
- SQL injection prevention via parameterized queries
- XSS prevention via proper escaping

### API Key Security
- Change default API key in production
- Use environment variables for sensitive data
- Implement rate limiting for external endpoints

## 🖼️ **Image Upload & Processing:**

### **How Images Work:**
The API automatically handles image uploads from URLs and processes them exactly like WilCity does:

1. **Download Images:** Images are downloaded from provided URLs
2. **WordPress Upload:** Images are saved to WordPress uploads directory (`wp-content/uploads/YYYY/MM/`)
3. **Create Attachments:** WordPress attachment posts are created with proper metadata
4. **Database Storage:** Attachment IDs and URLs are stored in postmeta fields
5. **WilCity Compatibility:** Images work seamlessly with WilCity theme

### **Image Types Supported:**
- **Cover Image:** Main listing image (displayed prominently)
- **Logo:** Business logo image
- **Gallery:** Multiple images for listing gallery

### **Image Processing Flow:**
```
Mobile App Image URL → API Download → WordPress Uploads → Attachment Post → PostMeta Storage
```

### **Example Image Upload:**
```javascript
// Upload cover image
const coverResponse = await fetch('/api/wordpress/upload-image/', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer ' + token,
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        image_url: 'https://example.com/cover.jpg',
        image_type: 'cover_image'
    })
});

const coverData = await coverResponse.json();
// Returns: { attachment_id: 123, image_url: 'https://site.com/wp-content/uploads/...' }

// Use in listing creation
const listingResponse = await fetch('/api/wordpress/create/', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer ' + token,
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        title: 'My Business',
        description: 'Business description',
        cover_image: coverData.image_url,
        cover_image_id: coverData.attachment_id,
        // ... other fields
    })
});
```

### **Automatic Image Processing:**
When creating listings, you can provide image URLs directly and the API will:
- Automatically download and upload images to WordPress
- Create proper attachment posts
- Store attachment IDs in the correct database fields
- Return processed image information

---

## Installation and Setup

### 1. Add to Django Settings
```python
INSTALLED_APPS = [
    # ... existing apps
    'wordpress_integration',
]

DATABASES = {
    'wordpress': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'noticeboardco_maxi',
        'USER': 'noticeboardco_maxi',
        'PASSWORD': 'D.uA15d%u*[p',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    }
}
```

### 2. Run Migrations
```bash
python manage.py makemigrations wordpress_integration
python manage.py migrate
```

### 3. Update URLs
```python
urlpatterns = [
    # ... existing patterns
    path('api/wordpress/', include('wordpress_integration.urls')),
]
```

### 4. Configure API Key
Update the API key in `wordpress_integration/views.py`:
```python
if api_key != 'your-secret-api-key':  # Change this
```

## Testing

### Test Data Example
```json
{
    "title": "Test Restaurant",
    "description": "A wonderful restaurant serving local cuisine",
    "tagline": "Best food in town",
    "phone": "+263 77 123 4567",
    "email": "info@testrestaurant.co.zw",
    "website": "https://testrestaurant.co.zw",
    "address": "123 Test Street, Harare, Zimbabwe",
    "lat": "-17.8292",
    "lng": "31.0522",
    "price_range": "$$",
    "minimum_price": "15",
    "maximum_price": "50",
    "social_networks": {
        "facebook": "https://facebook.com/testrestaurant"
    },
    "gallery": [
        {
            "src": "https://example.com/restaurant.jpg",
            "id": "123"
        }
    ],
    "post_type": "listing",
    "plan_id": 1
}
```

### cURL Examples

#### Create Listing (Authenticated)
```bash
curl -X POST "https://noticeapi.noticeboard.co.zw/api/wordpress/create/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Listing",
    "description": "Test description",
    "tagline": "Test tagline",
    "phone": "+263 77 123 4567",
    "post_type": "listing"
  }'
```

#### Create Listing (External API)
```bash
curl -X POST "https://noticeapi.noticeboard.co.zw/api/wordpress/external/create/" \
  -H "X-API-Key: your-secret-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "display_name": "Test User",
    "title": "External Test Listing",
    "description": "External test description",
    "post_type": "listing"
  }'
```

## Integration with NoticeApp

### Mobile App Integration
The API is designed to work seamlessly with your existing NoticeApp mobile application:

1. **User Authentication**: Uses existing JWT tokens from NoticeApp
2. **Data Sync**: Automatically syncs NoticeApp listings to WordPress
3. **User Mapping**: Maps NoticeApp users to WordPress users
4. **Real-time Updates**: Updates both databases simultaneously

### Web Integration
For web-based listings, you can use the external API endpoint with API key authentication.

## Monitoring and Logging

### Logging Configuration
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': 'wordpress_integration.log',
        },
    },
    'loggers': {
        'wordpress_integration': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
```

### Monitoring Endpoints
- Check WordPress database connectivity
- Monitor API response times
- Track successful/failed listing creations
- Monitor user creation and mapping

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Check WordPress database credentials
   - Verify database server is running
   - Check network connectivity

2. **User Creation Failed**
   - Verify NoticeUser exists in NoticeApp
   - Check email format validation
   - Ensure unique username generation

3. **Listing Creation Failed**
   - Validate required fields
   - Check JSON format for complex fields
   - Verify WordPress user exists

4. **Permission Errors**
   - Check JWT token validity
   - Verify API key for external endpoints
   - Ensure user has proper permissions

### Debug Mode
Enable debug logging to troubleshoot issues:
```python
DEBUG = True
LOGGING['loggers']['wordpress_integration']['level'] = 'DEBUG'
```

## Production Considerations

### Performance Optimization
- Use database connection pooling
- Implement caching for frequently accessed data
- Optimize database queries
- Use async processing for bulk operations

### Security Hardening
- Use strong API keys
- Implement rate limiting
- Enable HTTPS only
- Regular security audits

### Backup Strategy
- Regular WordPress database backups
- NoticeApp database backups
- API configuration backups
- Test restore procedures

This WordPress Integration API provides a complete workaround to bypass WilCity's endpoints while maintaining full compatibility with the existing database structure and theme functionality.





# WordPress Integration API - Complete Usage Guide

## 🎯 **YES! This workaround can do everything you need:**

### **✅ Complete Capabilities:**

1. **✅ Get Categories & Tags** - For filtering listings
2. **✅ Create Listings Directly** - Bypass WilCity completely  
3. **✅ Auto User Sync** - NoticeApp users → WordPress users
4. **✅ Create WordPress Accounts** - For users not in WordPress
5. **✅ Full Field Support** - All WilCity fields supported
6. **✅ External API** - Can be hosted and used by any system

## 🚀 **How It Works:**

### **1. User Synchronization**
```python
# When a NoticeApp user posts a listing:
# 1. Check if WordPress user exists (by email)
# 2. If not, create WordPress user automatically
# 3. Sync user info (display_name, photo_url, etc.)
# 4. Create listing with proper WordPress user ID
```

### **2. Category & Tag Management**
```python
# Get existing categories for filtering
GET /api/wordpress/categories/

# Create new categories if needed
POST /api/wordpress/categories/create/
{
    "name": "Restaurants",
    "slug": "restaurants", 
    "description": "Food and dining"
}
```

### **3. Complete Listing Creation**
```python
# Create listing with all fields
POST /api/wordpress/create/
{
    "title": "My Business",
    "description": "Full description",
    "categories": [1, 2],  # WordPress category IDs
    "tags": [3, 4],        # WordPress tag IDs
    "phone": "+263 77 123 4567",
    "address": "123 Main St, Harare",
    "lat": "-17.8292",
    "lng": "31.0522",
    "gallery": [...],
    "social_networks": {...}
}
```

## 📱 **Mobile App Integration:**

### **Step 1: Get Categories for Filtering**
```javascript
const categories = await fetch('/api/wordpress/categories/', {
    headers: { 'Authorization': 'Bearer ' + jwt_token }
});
```

### **Step 2: Sync User to WordPress**
```javascript
const syncUser = await fetch('/api/wordpress/sync-user/', {
    method: 'POST',
    headers: { 'Authorization': 'Bearer ' + jwt_token }
});
```

### **Step 3: Create Listing**
```javascript
const createListing = await fetch('/api/wordpress/create/', {
    method: 'POST',
    headers: {
        'Authorization': 'Bearer ' + jwt_token,
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        title: 'My Business',
        description: 'Business description',
        categories: [1, 2],
        phone: '+263 77 123 4567',
        address: '123 Main St, Harare',
        post_type: 'listing'
    })
});
```

## 🌐 **External System Integration:**

### **For Other Apps/Websites:**
```bash
curl -X POST "https://noticeapi.noticeboard.co.zw/api/wordpress/external/create/" \
  -H "X-API-Key: your-secret-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "display_name": "User Name",
    "title": "External Listing",
    "description": "From external system",
    "categories": [1],
    "post_type": "listing"
  }'
```

## 🔧 **Setup Instructions:**

### **1. Install & Configure**
```bash
cd noticeapi
python manage.py makemigrations wordpress_integration
python manage.py migrate
```

### **2. Test Connection**
```bash
python manage.py wp_integration test-connection
```

### **3. Sync Existing Users**
```bash
python manage.py wp_integration sync --limit 100
```


## 📊 **Database Flow:**

```
NoticeApp User → WordPress User (Auto-created)
     ↓
NoticeApp Listing → WordPress Post + PostMeta
     ↓
Categories/Tags → WordPress Taxonomies
     ↓
Result: Fully compatible with WilCity theme
```

## 🎯 **Key Benefits:**

1. **✅ No WilCity Dependency** - Completely bypasses WilCity API
2. **✅ Direct Database Access** - Uses your existing WordPress database
3. **✅ Auto User Creation** - Creates WordPress users automatically
4. **✅ Full Compatibility** - Works with existing WilCity theme
5. **✅ External API** - Can be used by any system
6. **✅ Category Management** - Get/create categories for filtering
7. **✅ Complete Field Support** - All WilCity fields supported

## 🚀 **Ready to Deploy:**

Your API is now ready to:
- ✅ Host on your server
- ✅ Create listings directly in WordPress
- ✅ Sync NoticeApp users automatically
- ✅ Handle categories and filtering
- ✅ Work with your mobile app
- ✅ Support external integrations

## 📞 **Next Steps:**

1. **Test the API** using the provided test script
2. **Update your mobile app** to use the new endpoints
3. **Deploy to production** server
4. **Configure API keys** for external access
5. **Start creating listings** via the workaround!

**🎉 You now have a complete WordPress listing creation system that bypasses WilCity and works directly with your database!**
