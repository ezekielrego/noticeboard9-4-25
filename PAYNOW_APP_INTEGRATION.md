Paynow Express Checkout — App Integration Guide

This guide explains how the React Native app should interact with the Noticeboard backend to open the Paynow Express Checkout in a WebView, test the flow, and verify completion.

Hosts and base URLs
-------------------
The Django settings expose these hosts in `noticeboard_api/settings.py` (ALLOWED_HOSTS):

- api.noticeboard.co.zw
- noticeapi.noticeboard.co.zw
- localhost
- 127.0.0.1

Use the appropriate host for your deployment. For example:

- Production API base: https://noticeapi.noticeboard.co.zw
- Staging/local: http://localhost:8000 (or your local host + port)

Endpoints
---------
All endpoints are under the root app include. Example base: https://noticeapi.noticeboard.co.zw

1) Create checkout (official)
- POST /payments/create-checkout
- Auth: Include Authorization header with the user's Bearer token. If no token present, the server may fallback to guest id headers.
- Body (JSON):
  {
    "listing_id": 12345,     // WordPress listing ID (required)
    "package_id": 1          // optional: ID of ListingPackage
  }
- Response (success):
  {
    "status": "success",
    "message": "ok",
    "checkout_url": "/payments/checkout/12/",
    "payment_id": 12
  }
- Use: The app should build the full URL (e.g. https://noticeapi.noticeboard.co.zw/payments/checkout/12/) and open it in a WebView.

2) Create debug checkout (DEBUG only)
- POST /payments/create-debug-checkout
- No authentication required (only available if Django DEBUG=True). Creates a test listing, package and payment, and returns a checkout_url to use in development.
- Response shape same as above.

3) Checkout page (open in WebView)
- GET /payments/checkout/<payment_id>/
- This returns a mobile-friendly HTML page where the user chooses Ecocash/OneMoney and inputs a phone number.
- After submission the server initiates a Paynow mobile checkout and redirects to the wait page.

4) Checkout wait page
- GET /payments/checkout-wait/<payment_id>/
- Polls backend for status and will redirect (client-side) once payment completes or fails.

5) Checkout status
- GET /payments/checkout-status/<payment_id>/
- Returns JSON with current payment status: pending/processing/completed/failed.
- Example: {"status":"success","message":"ok","payment_status":"processing"}

Typical App Flow
----------------
1. App POSTs to `/payments/create-checkout` with listing and package IDs and the user's Bearer token.
2. Receives `checkout_url` and `payment_id`.
3. App opens the full URL in a WebView: `${API_BASE}${checkout_url}`.
4. User picks provider and phone number and taps Pay.
5. Server starts Paynow checkout and redirects the WebView to `/payments/checkout-wait/<payment_id>/`.
6. Wait page polls `/payments/checkout-status/<payment_id>/` every few seconds. When backend reports `payment_status: "completed"`, the wait page will redirect to `/` (you can customize this) — the WebView will navigate accordingly.
7. Optionally, the app can also poll `/payments/checkout-status/<payment_id>/` from native code (outside the WebView) to update the UI.

WebView suggestions
-------------------
- Open the checkout URL in an in-app WebView (not external browser) so the user can complete mobile money prompt on their device.
- Handle navigation changes from the WebView. If the page redirects to your app domain success URL, close the WebView and refresh listing/receipt views.
- The HTML is responsive but keep the WebView full screen for the best UX.

Testing locally (quick)
-----------------------
1. Ensure DEBUG=True in your `noticeboard_api/settings.py`.
2. Run server:

```powershell
python manage.py runserver 0.0.0.0:8000
```

3. Create a debug checkout:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/payments/create-debug-checkout" -ContentType 'application/json'
```

4. The response contains `checkout_url`, e.g. `/payments/checkout/5/`.
   Open `http://localhost:8000/payments/checkout/5/` in the WebView.

Paynow configuration & env
-------------------------
Ensure these are set in your environment or `.env` (the project uses `decouple`):
- PAYNOW_INTEGRATION_ID
- PAYNOW_INTEGRATION_KEY
- PAYNOW_RETURN_URL (optional)
- PAYNOW_RESULT_URL (optional)

These are read in `noticeboard_api/settings.py`. If they are set, Paynow initiation will be attempted by the server when the user submits the checkout form. If missing, the server returns a helpful error.

Migrations
----------
After pulling these changes you must run DB migrations to create the new models:

```powershell
python manage.py makemigrations noticeapp
python manage.py migrate
```

Administration
--------------
- Visit /admin/ and log in as a superuser.
- Create `ListingPackage` items associated with `Listing` (or leave them blank and use the debug helper).
- Create `ListingOwner` to map `Listing.wp_listing_id` to a `NoticeUser` so owners can receive notifications (owner mapping is manual for now).

Notes & recommended production changes
--------------------------------------
- Add a Paynow result webhook endpoint to securely accept asynchronous updates from Paynow and mark the payment completed. The project currently polls Paynow using the poll_url; webhooks are more reliable in production.
- Ensure email settings are valid so the server can notify purchaser/owner/admin on success.
- Consider requiring authentication for the checkout page if you want to avoid exposing payment pages publicly. The current design expects the app to open them in a WebView.

If you want, I can next:
- Add a Paynow webhook endpoint (`/api/paynow/result/`) to process Paynow server calls and update payments + send notification emails.
- Add email notifications on successful payment to purchaser, owner and admin@noticeboard.co.zw.
- Add a small test that posts to `/payments/create-debug-checkout` and asserts a checkout_url is returned.

---
Created: 2025-10-23
