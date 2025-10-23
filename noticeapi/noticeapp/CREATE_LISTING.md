# Create Local Listings (NoticeApp)

This guide shows how to create local listings in NoticeApp, upload photos/videos, manage categories, and fetch details. These endpoints are separate from WordPress; they work with the local models `UserListing`, `UserListingMedia`, and `UserCategory`.

Base URL examples:
- Local dev: `http://127.0.0.1:8000`
- Production: use your NoticeAPI host (e.g., `https://noticeapi.noticeboard.co.zw`)

All JSON responses use the structure:
```json
{ "status": "success" | "error", "message": "...", ... }
```

Auth options:
- Bearer JWT: `Authorization: Bearer <token>`
- Guest mode: provide `X-Guest-Id: <stable-uuid-or-id>` and optional `X-Guest-Name` headers

---

## 1) Create or List Categories

List categories
```
GET /user/categories
```

Create or upsert a category (requires auth or guest headers)
```
POST /user/categories
Content-Type: application/json

{
  "name": "Accommodation",
  "slug": "accommodation",            // optional; auto-generated from name if omitted
  "description": "Places to stay"     // optional
}
```

Response
```json
{ "status": "success", "message": "ok", "id": 12, "name": "Accommodation", "slug": "accommodation" }
```

---

## 2) Create a Listing (JSON or Multipart)

Create via JSON (no file uploads)
```
POST /user/listings
Content-Type: application/json
Authorization: Bearer <token>

{
  "title": "Sunset Lodge",
  "tagline": "Stay with us",
  "location": "Harare, Zimbabwe",
  "phone": "+263771234567",
  "website": "https://sunset.example.com",
  "socialsJson": { "facebook": "https://facebook.com/sunset" },
  "descriptionHtml": "<p>Lovely stay, free Wi‑Fi.</p>",
  "descriptionText": "Lovely stay, free Wi‑Fi.",
  "wpListingId": 12345                 // optional: link to existing WP listing id
}
```

Create with uploads (photos/videos) using multipart/form-data
```
POST /user/listings
Content-Type: multipart/form-data
Authorization: Bearer <token>

Fields:
- title (text)                                [required]
- tagline, location, phone, website (text)    [optional]
- socialsJson (text, JSON string)             [optional]
- descriptionHtml, descriptionText (text)     [optional]
- wpListingId (number)                        [optional]
- coverImage (file)                           [optional]
- logo (file)                                 [optional]
- gallery (file, repeatable)                  [optional]
- videos (file, repeatable)                   [optional]
```

Success response
```json
{ "status": "success", "message": "Created", "id": 101 }
```

---

## 3) Assign Categories to a Listing

You can assign by ids and/or slugs in one request.
```
POST /user/listings/{id}/categories
Content-Type: application/json
Authorization: Bearer <token>

{
  "categoryIds": [12, 15],
  "slugs": ["accommodation", "restaurant"]
}
```

Response
```json
{ "status": "success", "message": "ok", "assigned": [ {"id":12,"name":"Accommodation","slug":"accommodation"} ] }
```

---

## 4) Fetch a Listing (WP‑compatible shape)

Detail (returns `oResults` similar to Wilcity/WP)
```
GET /user/listings/{id}
```

Photos
```
GET /user/listings/{id}/photos
```

Videos
```
GET /user/listings/{id}/videos
```

HTML description for WebView
```
GET /user/listings/{id}/html
Content-Type: text/html
```

Notes
- `oResults.footerCard` includes a taxonomy block with assigned categories for UI chips.
- Media URLs come from your Django `MEDIA_URL`. Ensure MEDIA settings are configured and, in development, `urlpatterns` serve media when `DEBUG=True`.

---

## 5) Listing & Category Listing (Admin)

- Django admin → manage `UserListing`, `UserListingMedia`, `UserCategory`.
- Useful for audits, ordering gallery, or manual edits.

---

## 6) cURL Examples

Create a category
```bash
curl -X POST http://127.0.0.1:8000/user/categories \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"Accommodation"}'
```

Create a listing (JSON)
```bash
curl -X POST http://127.0.0.1:8000/user/listings \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "title":"Sunset Lodge",
    "location":"Harare",
    "descriptionHtml":"<p>Lovely stay.</p>",
    "socialsJson":{"facebook":"https://facebook.com/sunset"}
  }'
```

Create a listing with images (multipart)
```bash
curl -X POST http://127.0.0.1:8000/user/listings \
  -H "Authorization: Bearer $TOKEN" \
  -F title="Sunset Lodge" \
  -F location="Harare" \
  -F coverImage=@cover.jpg \
  -F logo=@logo.png \
  -F gallery=@room1.jpg \
  -F gallery=@room2.jpg \
  -F videos=@tour.mp4
```

Assign categories
```bash
curl -X POST http://127.0.0.1:8000/user/listings/101/categories \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"slugs":["accommodation","restaurant"]}'
```

Fetch detail for rendering
```bash
curl http://127.0.0.1:8000/user/listings/101
```

---

## 7) Troubleshooting

- 401 Unauthorized: Provide `Authorization: Bearer <token>` or guest headers `X-Guest-Id`.
- 400 Missing fields: `title` is required when creating a listing.
- Media not loading: verify `MEDIA_URL` is correct and URLs are reachable.


