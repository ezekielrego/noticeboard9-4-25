# WordPress Integration API - Critical Issues & Implementation Guide

## 🚨 **URGENT: Authentication Issues**

### **Current Problem:**
All WordPress API endpoints are returning **401 Unauthorized** errors:
- `GET /api/wordpress/categories/` → 401
- `POST /api/wordpress/sync-user/` → 401  
- `POST /api/wordpress/create/` → 401

### **Root Cause Analysis:**
The mobile app is sending JWT tokens correctly, but the WordPress API endpoints are not properly configured to accept them.

---

## 📋 **Required API Endpoints Implementation**

### **1. Categories Endpoint (HIGH PRIORITY)**
```http
GET /api/wordpress/categories/
Authorization: Bearer <jwt_token>
```

**Expected Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "Restaurants",
      "slug": "restaurants",
      "description": "Food and dining establishments"
    },
    {
      "id": 2,
      "name": "Retail",
      "slug": "retail", 
      "description": "Shopping and retail stores"
    }
  ]
}
```

**Current Status:** ❌ Returns 401 Unauthorized
**Needed:** ✅ Implement with proper JWT authentication

---

### **2. User Sync Endpoint (HIGH PRIORITY)**
```http
POST /api/wordpress/sync-user/
Authorization: Bearer <jwt_token>
```

**Expected Response:**
```json
{
  "success": true,
  "wp_user_id": 123,
  "message": "User synced successfully"
}
```

**Current Status:** ❌ Returns 401 Unauthorized
**Needed:** ✅ Implement with proper JWT authentication

---

### **3. Create Listing Endpoint (CRITICAL)**
```http
POST /api/wordpress/create/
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
  "tags": ["restaurant", "food", "delivery"],
  "post_type": "listing",
  "plan_id": 1,
  "cover_image": "https://example.com/cover.jpg",
  "cover_image_id": "456",
  "logo": "https://example.com/logo.jpg",
  "logo_id": "789",
  "business_hours": {
    "monday": {
      "firstOpenHour": "09:00",
      "firstCloseHour": "17:00",
      "secondOpenHour": "",
      "secondCloseHour": ""
    }
  }
}
```

**Expected Response:**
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

**Current Status:** ❌ Returns 401 Unauthorized
**Needed:** ✅ Implement with proper JWT authentication

---

## 🔧 **Authentication Configuration**

### **JWT Token Validation:**
The mobile app sends JWT tokens in the format:
```
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
```

### **Required Django Settings:**
```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

# JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=24),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
}
```

### **WordPress Integration Views:**
```python
# views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_categories(request):
    # Implementation here
    pass

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def sync_user(request):
    # Implementation here
    pass

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_listing(request):
    # Implementation here
    pass
```

---

## 🚀 **Additional Endpoints Needed**

### **4. Image Upload Endpoint**
```http
POST /api/wordpress/upload/image/
Authorization: Bearer <jwt_token>
Content-Type: multipart/form-data
```

**Request Body:**
```
file: <image_file>
type: cover_image|logo|gallery
```

**Expected Response:**
```json
{
  "success": true,
  "image_url": "https://example.com/uploads/image.jpg",
  "image_id": "123",
  "attachment_id": "456"
}
```

### **5. Tags Endpoint**
```http
GET /api/wordpress/tags/
Authorization: Bearer <jwt_token>
```

**Expected Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "restaurant",
      "slug": "restaurant"
    }
  ]
}
```

---

## 🐛 **Debugging Information**

### **Current Token Format:**
The mobile app is sending JWT tokens with the following characteristics:
- **Format:** `Bearer <token>`
- **Length:** ~200+ characters
- **Type:** JWT (JSON Web Token)
- **Source:** NoticeApp authentication system

### **Error Details:**
```json
{
  "status": 401,
  "statusText": "Unauthorized",
  "data": "Authentication credentials were not provided.",
  "headers": {
    "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
  }
}
```

---

## ⚡ **Immediate Action Required**

### **Priority 1 (URGENT):**
1. **Fix authentication** on all WordPress API endpoints
2. **Implement categories endpoint** with proper JWT validation
3. **Implement create listing endpoint** with full data processing
4. **Test with mobile app** JWT tokens

### **Priority 2 (HIGH):**
1. **Implement user sync endpoint**
2. **Add image upload functionality**
3. **Implement tags endpoint**
4. **Add proper error handling**

### **Priority 3 (MEDIUM):**
1. **Add listing update endpoint**
2. **Implement listing retrieval endpoint**
3. **Add bulk operations**
4. **Performance optimization**

---

## 📞 **Testing Instructions**

### **1. Test Authentication:**
```bash
curl -X GET "https://noticeapi.noticeboard.co.zw/api/wordpress/categories/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json"
```

### **2. Test Listing Creation:**
```bash
curl -X POST "https://noticeapi.noticeboard.co.zw/api/wordpress/create/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Listing",
    "description": "Test description",
    "phone": "+263 77 123 4567",
    "post_type": "listing"
  }'
```

---

## 📋 **Success Criteria**

### **✅ Endpoints Working:**
- [ ] Categories endpoint returns 200 with data
- [ ] User sync endpoint returns 200 with success
- [ ] Create listing endpoint returns 200 with listing ID
- [ ] All endpoints accept JWT authentication
- [ ] Proper error responses for invalid requests

### **✅ Mobile App Integration:**
- [ ] Categories load successfully in app
- [ ] Users can create listings without errors
- [ ] Authentication state persists correctly
- [ ] All form fields are processed properly

---

## 🎯 **Expected Timeline**

- **Authentication Fix:** 1-2 days
- **Categories Endpoint:** 1 day
- **Create Listing Endpoint:** 2-3 days
- **Image Upload:** 3-5 days
- **Full Testing:** 1-2 days

**Total Estimated Time:** 1-2 weeks for complete implementation

---

## 📧 **Contact Information**

For questions or clarifications about this implementation:
- **Mobile App Developer:** Available for testing and integration
- **API Documentation:** Available in WORDPRESS_INTEGRATION_API.md
- **Test Environment:** Ready for API testing

**The mobile app is fully ready and waiting for the API endpoints to be implemented!** 🚀
