# Frontend to Backend API Communication

## Purchase Ticket Flow - What Frontend Sends

### 1. Navigation Parameters
When user clicks "Purchase Ticket" button, the frontend navigates to:
```javascript
navigation.navigate('PaynowWebView', { 
  listingId: 19044,  // WordPress listing ID
  packageId: null    // Optional package ID
});
```

### 2. Direct URL Creation
The frontend creates a direct URL without API calls:
```javascript
const checkoutUrl = `${socialApi.defaults.baseURL}/payments/checkout/${listingId}/`;
// Result: https://noticeapi.noticeboard.co.zw/payments/checkout/19044/
```

### 3. WebView Request Headers
When the WebView loads the URL, it sends these headers:

#### Authentication Headers
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjo2LCJlbWFpbCI6ImV6ZWtpZWxyZWdvMDFAZ21haWwuY29tIiwiZXhwIjoxNzYzNzk5NjU5LCJpYXQiOjE3NjEyMDc2NTksInR5cCI6IkpXVCJ9.4_gCoJZDGi_DmLWCbtrkzS48_iuRxiiJ3iWbH_RHVoA
```

#### Guest Headers (Fallback)
```
X-Guest-Id: gid_1761130457064_x7z4reya
X-Guest-Name: Guest-REYA
```

#### Standard Headers
```
Content-Type: application/json
Accept: application/json, text/plain, */*
```

### 4. JWT Token Payload
When decoded, the JWT contains:
```json
{
  "user_id": 6,
  "email": "ezekielrego01@gmail.com", 
  "exp": 1763799659,
  "iat": 1761207659,
  "typ": "JWT"
}
```

## Backend Requirements

### URL Pattern
```
GET /payments/checkout/{listing_id}/
```

### Authentication
1. Extract JWT from `Authorization` header
2. Decode and verify JWT token
3. Get `user_id` from token payload
4. Look up user in database
5. Use guest headers if no valid JWT

### Expected Response
Return the `paynow_checkout.html` template with:
- Listing information
- Package options
- Phone number input form
- Payment method selection (Ecocash/OneMoney)

### Database Operations Needed
1. Get or create `Listing` with `wp_listing_id`
2. Get available `ListingPackage` objects
3. Create `ListingPayment` record
4. Return checkout form HTML

## Summary
**Frontend sends**: Direct URL + JWT token in headers
**Backend receives**: URL with listing_id + authenticated user
**Backend returns**: HTML checkout form for payment
