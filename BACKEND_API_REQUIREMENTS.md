# Backend API Requirements for Account Features

## Overview
The mobile app needs two new API endpoints to support Payment and Claim Listing features in the Account screen. These features should only be visible when the API returns `enabled: true` for each feature.

## Required API Endpoints

### 1. Account Features Endpoint

**Endpoint:** `GET /account/features`

**Purpose:** Returns which account features are enabled for the current user.

**Authentication:** Bearer token required

**Response Format:**
```json
{
  "status": "success",
  "message": "Account features retrieved",
  "data": {
    "paymentEnabled": true,
    "claimEnabled": false
  }
}
```

**Response Fields:**
- `paymentEnabled` (boolean): Whether payment features are available for this user
- `claimEnabled` (boolean): Whether claim listing features are available for this user

**Error Response:**
```json
{
  "status": "error",
  "message": "Unauthorized",
  "code": 401
}
```

### 2. Payment Webview Endpoint

**Endpoint:** `GET /payment`

**Purpose:** Serves the payment management web interface.

**Query Parameters:**
- `user_token` (string): JWT token of the authenticated user
- `type` (string): Always "payment" for this feature

**Example URL:**
```
https://noticeapi.noticeboard.co.zw/payment?user_token=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...&type=payment
```

**Response:** HTML page for payment management

### 3. Claim Listing Webview Endpoint

**Endpoint:** `GET /claim`

**Purpose:** Serves the claim listing web interface.

**Query Parameters:**
- `user_token` (string): JWT token of the authenticated user
- `type` (string): Always "claim" for this feature

**Example URL:**
```
https://noticeapi.noticeboard.co.zw/claim?user_token=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...&type=claim
```

**Response:** HTML page for claim listing management

## Implementation Notes

### Security Considerations
1. **Token Validation:** Both webview endpoints must validate the JWT token
2. **User Authentication:** Ensure the token is valid and not expired
3. **Authorization:** Check if the user has permission to access these features

### Feature Toggle Logic
The `/account/features` endpoint should implement business logic to determine when features are enabled:

**Payment Feature (`paymentEnabled`):**
- User must be authenticated
- User must have a valid subscription or account status
- Payment system must be available

**Claim Listing Feature (`claimEnabled`):**
- User must be authenticated
- User must have permission to claim listings
- Claim system must be available

### Error Handling
- If `/account/features` returns an error or is unavailable, both features default to `false` (hidden)
- If webview endpoints return errors, show appropriate error messages to users
- Handle token expiration gracefully

### Mobile App Integration
The mobile app will:
1. Call `/account/features` on Account screen load
2. Show/hide buttons based on API response
3. Open webviews with user token when buttons are pressed
4. Handle authentication errors gracefully

## Testing Requirements

### Test Cases
1. **Authenticated user with both features enabled**
   - Should return `paymentEnabled: true, claimEnabled: true`
   - Both buttons should be visible in mobile app

2. **Authenticated user with no features enabled**
   - Should return `paymentEnabled: false, claimEnabled: false`
   - No buttons should be visible in mobile app

3. **Unauthenticated user**
   - Should return 401 error
   - No buttons should be visible in mobile app

4. **Webview endpoints**
   - Should validate token and serve appropriate pages
   - Should handle invalid/expired tokens

## Priority
**HIGH** - These features are required for app publication and user experience.

## Timeline
Please implement these endpoints as soon as possible. The mobile app is ready to integrate and will gracefully handle API unavailability by hiding the features.

## Contact
For questions about mobile app integration, contact the mobile development team.
