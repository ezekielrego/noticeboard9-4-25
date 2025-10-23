## Noticeapp API

Base URL: http://127.0.0.1:8000

All responses follow this structure:
```
{
  "status": "success" | "error",
  "message": "human readable message",
  ... data fields ...
}
```

## Database schema

Tables created in the new `noticeapp` (separate from your existing `core` users):

- users (model: `NoticeUser`)
  - id: bigint pk
  - email: varchar unique, indexed lowercased
  - password_hash: varchar (Django hasher; argon2 if available)
  - display_name: varchar(120)
  - created_at: datetime

- email_verifications (model: `EmailVerification`)
  - id: bigint pk
  - email: varchar
  - code: char(6)
  - purpose: enum('verify','reset')
  - expires_at: datetime
  - used_at: datetime nullable
  - created_at: datetime
  - indexes:
    - (email, purpose)

- listings (model: `Listing`)
  - id: bigint pk
  - wp_listing_id: bigint unique (WordPress/Wilcity listing id)
  - last_seen_at: datetime (updated when synced)

- likes (model: `Like`)
  - id: bigint pk
  - listing_id: bigint fk -> listings.wp_listing_id (via `to_field`)
  - user_id: bigint fk -> users.id
  - created_at: datetime
  - constraints:
    - unique(listing_id, user_id)

- comments (model: `Comment`)
  - id: bigint pk
  - listing_id: bigint fk -> listings.wp_listing_id
  - user_id: bigint fk -> users.id
  - text: text
  - created_at: datetime
  - indexes:
    - (listing_id, created_at)

- devices (model: `Device`)
  - id: bigint pk
  - user_id: bigint fk -> users.id
  - platform: enum('ios','android')
  - token: varchar(255)
  - created_at: datetime
  - indexes:
    - (user_id)

- notifications (model: `Notification`)
  - id: bigint pk
  - user_id: bigint fk -> users.id
  - type: varchar(50)
  - payload_json: json
  - created_at: datetime
  - read_at: datetime nullable
  - indexes:
    - (user_id, created_at)

Notes
- `likes.listing_id` and `comments.listing_id` reference `listings.wp_listing_id` (not `listings.id`) so everything keys directly by Wilcity ID.
- Minimal mirror of listings: only `wp_listing_id` and `last_seen_at` are stored.
- Emails are sent through Django SMTP settings; codes expire in 15 minutes.

### Health
- GET /health → { status, message: "ok", time }

### Auth
- POST /auth/register
  - Body: { email, password, displayName }
  - Success: { status: "success", message: "Verification code sent" }

- POST /auth/verify
  - Body: { email, code }
  - Success: { status: "success", message: "Verified", token, user }

- POST /auth/login
  - Body: { username, password }
  - Success: { status: "success", message: "Logged in", token, user }

- POST /auth/request-reset
  - Body: { email }
  - Success: { status: "success", message: "Reset code sent" }

- POST /auth/reset
  - Body: { email, code, newPassword }
  - Success: { status: "success", message: "Password reset successful" }

### Devices
- POST /me/push-token
  - Headers: Authorization: Bearer <token>
  - Body: { platform: "ios"|"android", token }
  - Success: { status: "success", message: "Push token saved" }

### Profile
- GET /me
  - Headers: Authorization: Bearer <token>
  - Success: { status: "success", message: "ok", user: { id, email, displayName, photoUrl } }
- PATCH /me
  - Headers: Authorization: Bearer <token>
  - Body: { displayName?, photoUrl? }
  - Success: { status: "success", message: "Profile updated", user }

### Likes
- POST /listings/:listingId/like
  - Headers: Authorization: Bearer <token>
  - Body: { action: "like" | "unlike" }
  - Success: { status: "success", message, liked, likesCount }
  - Side-effect: when likesCount >= 2, a Notification(type="listing_trending") is stored

- GET /listings/:listingId/likes/count
  - Success: { status: "success", message, likesCount }

- POST /listings/:listingId/likes/manual (admin)
  - Header: X-Admin-Key: <SOCIAL_ADMIN_KEY>
  - Body: { amount?: 1 }
  - Success: { status: "success", message: "Manual likes updated", likesCount }

### Comments
- POST /listings/:listingId/comments
  - Headers: Authorization: Bearer <token>
  - Body: { text }
  - Success: { status: "success", message: "Comment added", comment }
  - Side-effect: when comments count >= 2, a Notification(type="listing_discussion") is stored
### Notifications
- GET /notifications
  - Headers: Authorization: Bearer <token>
  - Success: { status: "success", message: "ok", notifications: [{ id, type, payload, createdAt, readAt }] }

- GET /listings/:listingId/comments?cursor=...&limit=20
  - Success: { status: "success", message: "Comments fetched", comments, nextCursor }

### App Config
- GET /config
  - Success: { status: "success", message: "ok", config: { firebaseApiKey, googleAuthClientId, googleMapsApiKey } }
- POST /config/set (admin)
  - Header: X-Admin-Key: <SOCIAL_ADMIN_KEY>
  - Body: { firebaseApiKey?, googleAuthClientId?, googleMapsApiKey? }
  - Success: { status: "success", message: "Config updated" }

### Premium Listings
- GET /premium
  - Success: { status: "success", message: "ok", data: [{ id, title, priority }] }
- POST /premium (admin)
  - Header: X-Admin-Key: <SOCIAL_ADMIN_KEY>
  - Body: { id, title, priority?, active? }
  - Success: { status: "success", message: "Saved", item: { id, title, priority, active } }

### Sync (admin)
- POST /sync/listings
  - Header: X-Admin-Key: <SOCIAL_ADMIN_KEY>
  - Success: { status: "success", message: "Sync complete", added, updated }

---

## React Native examples

### Setup axios instances
```javascript
// services/api.js
import axios from 'axios';

export const socialApi = axios.create({ baseURL: 'http://127.0.0.1:8000' });

export function setAuthToken(token) {
  if (token) {
    socialApi.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    delete socialApi.defaults.headers.common.Authorization;
  }
}
```

### Register → Verify → Login
```javascript
import { socialApi, setAuthToken } from './api';

export async function register(email, password, displayName) {
  const { data } = await socialApi.post('/auth/register', { email, password, displayName });
  if (data.status !== 'success') throw new Error(data.message);
  return data.message;
}

export async function verify(email, code) {
  const { data } = await socialApi.post('/auth/verify', { email, code });
  if (data.status !== 'success') throw new Error(data.message);
  setAuthToken(data.token);
  return data.user;
}

export async function login(username, password) {
  const { data } = await socialApi.post('/auth/login', { username, password });
  if (data.status !== 'success') throw new Error(data.message);
  setAuthToken(data.token);
  return data.user;
}
```

### Likes and comments
```javascript
export async function likeListing(listingId, action) {
  const { data } = await socialApi.post(`/listings/${listingId}/like`, { action });
  if (data.status !== 'success') throw new Error(data.message);
  return { liked: data.liked, likesCount: data.likesCount };
}

export async function getLikesCount(listingId) {
  const { data } = await socialApi.get(`/listings/${listingId}/likes/count`);
  if (data.status !== 'success') throw new Error(data.message);
  return data.likesCount;
}

export async function addComment(listingId, text) {
  const { data } = await socialApi.post(`/listings/${listingId}/comments`, { text });
  if (data.status !== 'success') throw new Error(data.message);
  return data.comment;
}

export async function getComments(listingId, cursor, limit = 20) {
  const { data } = await socialApi.get(`/listings/${listingId}/comments`, { params: { cursor, limit } });
  if (data.status !== 'success') throw new Error(data.message);
  return { comments: data.comments, nextCursor: data.nextCursor };
}
```

### Error handling pattern
```javascript
try {
  await likeListing(16346, 'like');
} catch (e) {
  // e.message will be from { message }
}
```

---

## Notes
- JWT expires in 30 days; client should refresh by re-login.
- Rate limiting can be added via DRF throttling or middleware.
- CORS for dev: configure allowed origins in `settings.py` if needed.

