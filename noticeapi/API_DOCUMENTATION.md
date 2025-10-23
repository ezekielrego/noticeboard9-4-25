# Noticeboard API Documentation

Welcome to the Noticeboard API! This guide will help you get started, understand the structure, and use the API whether you are a beginner or an experienced developer.

---

## API Base URLs

- **Production:**
  - API: `https://api.noticeboard.co.zw/api/`
  - Token generator: `https://api.noticeboard.co.zw/api/generate-api`
- **Local development:**
  - API: `http://127.0.0.1:8000/api/`
  - Token generator: `http://127.0.0.1:8000/api/generate-api`

---

## Project Structure Overview

- `core/` — Contains all API logic (models, serializers, views, urls)
- `noticeboard_api/` — Project settings and main URL configuration
- `manage.py` — Django management script
- `db.sqlite3` — Default database (can be changed for production)

---

## Getting Started

### 1. Clone or Download the Project
- Place the project on your computer or server.

### 2. Set Up a Virtual Environment
- In the project folder, run:
  ```sh
  python -m venv venv
  venv\Scripts\activate  # On Windows
  # or
  source venv/bin/activate  # On Mac/Linux
  ```

### 3. Install Dependencies
- Run:
  ```sh
  pip install -r requirements.txt
  ```

### 4. Set Up the Database
- Run:
  ```sh
  python manage.py migrate
  ```

### 5. Create a Superuser
- Run:
  ```sh
  python manage.py createsuperuser
  ```

### 6. Run the Development Server
- Run:
  ```sh
  python manage.py runserver
  ```
- Visit: http://127.0.0.1:8000/api/

---

## Authentication

### 1. JWT (JSON Web Token)
- **Endpoints:**
  - `POST /api/login/` — Obtain access and refresh tokens
  - `POST /api/token/refresh/` — Refresh access token
- **Usage:**
  1. POST your email and password to `/api/login/`.
  2. Use the returned `access` token in the `Authorization` header:
     ```
     Authorization: Bearer <access_token>
     ```

### 2. Permanent API Token (Superusers Only)
- **Endpoint:**
  - `POST /api/api-token-auth/` — Obtain a permanent API token
- **Usage:**
  1. POST your superuser email and password to `/api/api-token-auth/`.
  2. Use the returned `token` in the `Authorization` header:
     ```
     Authorization: Token <token>
     ```
- **Token Generator Web Form:**
  - Visit `/api/generate-api` in your browser to generate a token interactively (superusers only).

### 3. User Registration
- **Endpoint:**
  - `POST /api/register/` — Register a new user (no authentication required)
- **Usage:**
  ```json
  {
    "name": "John Doe",
    "email": "john@example.com",
    "password": "securepassword123",
    "role": "customer"
  }
  ```

---

## How the API Works

- **All endpoints are under `/api/`** (e.g., `/api/users/`, `/api/businesses/`).
- **You must authenticate** using a valid token (JWT or permanent token) for most requests.
- **Permissions:**
  - Superusers have full access (CRUD) to all endpoints.
  - Regular users have restricted access based on their role.
  - Some endpoints (like ads) are publicly accessible.
- **Data is accessed and modified via HTTP methods:**
  - `GET` — Retrieve data
  - `POST` — Create new data
  - `PUT/PATCH` — Update data
  - `DELETE` — Remove data

---

## Main API Endpoints

| Resource                | List/CRUD Endpoint                    | Description                            |
|-------------------------|---------------------------------------|----------------------------------------|
| Users                   | `/api/users/`                         | Manage user accounts                   |
| Categories              | `/api/categories/`                    | Product/business categories            |
| Tags                    | `/api/tags/`                          | Business tags                          |
| Businesses              | `/api/businesses/`                    | Business listings                      |
| Business Locations      | `/api/locations/`                     | Business addresses                    |
| Business Hours          | `/api/business-hours/`                | Operating hours                        |
| Staff                   | `/api/staff/`                         | Business staff members                 |
| Business Media          | `/api/media/`                         | Business images/videos                 |
| Business Ratings        | `/api/business-ratings/`              | Business reviews                       |
| Staff Ratings           | `/api/staff-ratings/`                 | Staff reviews                          |
| Ticket Types            | `/api/ticket-types/`                  | Event ticket types                     |
| Tickets                 | `/api/tickets/`                       | Purchased tickets                      |
| Message Threads         | `/api/message-threads/`               | Message conversations                  |
| Messages                | `/api/messages/`                      | Direct messages                        |
| Favorite Businesses     | `/api/favorites/`                     | User's favorite businesses             |
| Notifications           | `/api/notifications/`                 | User notifications                     |
| Subscriptions           | `/api/subscriptions/`                 | Category/business subscriptions        |
| Products                | `/api/products/`                      | Product listings                       |
| Product Negotiations    | `/api/negotiations/`                  | Price negotiations                     |
| Chat Rooms              | `/api/chatrooms/`                     | Chat conversations                     |
| Chat Messages           | `/api/messages/`                      | Chat messages                          |
| Ads                     | `/api/ads/`                           | Advertisement banners                  |

Each endpoint supports standard HTTP methods (GET, POST, PUT, PATCH, DELETE) as appropriate.

---

## Model Reference & Examples

Below are the main models, their fields, relationships, and example API usage.

### User
- **Endpoint:** `/api/users/`
- **Description:** Represents a user (customer, business owner, staff, or admin).

| Field                    | Type           | Description                                  |
|--------------------------|----------------|----------------------------------------------|
| id                       | int            | Unique user ID                               |
| username                 | string         | Username (email-based)                       |
| email                    | string         | Email address (unique)                       |
| password                 | string         | Password (write-only)                        |
| first_name               | string         | First name                                   |
| last_name                | string         | Last name                                    |
| user_type                | string         | User role: business, staff, customer         |
| phone_number             | string         | Phone number (optional)                      |
| profile_picture          | file/url       | Profile image                                |
| email_verified           | boolean        | Whether email is verified                    |
| verification_token       | string         | Email verification token                     |
| notification_preferences | object         | JSON notification settings                   |
| last_seen                | datetime       | Last activity timestamp                      |
| last_login_ip            | string         | Last login IP address                        |
| region                   | string         | User's region                                |
| wallet_balance           | decimal        | Account balance                              |
| kyc_verified             | boolean        | KYC verification status                      |
| kyc_verified_at          | datetime       | KYC verification timestamp                   |
| training_points          | integer        | User training points                         |

**Relationships:**
- Related to many models (e.g., Business, Staff, Product, Message, Notification)

**Example GET response:**
```json
{
  "id": 1,
  "username": "john@example.com",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "user_type": "customer",
  "phone_number": "+1234567890",
  "profile_picture": null,
  "email_verified": true,
  "notification_preferences": {},
  "last_seen": "2024-07-17T12:00:00Z",
  "last_login_ip": "127.0.0.1",
  "region": "Harare",
  "wallet_balance": "0.00",
  "kyc_verified": false,
  "training_points": 0
}
```

**Example POST (Registration):**
```json
{
  "name": "Jane Smith",
  "email": "jane@example.com",
  "password": "securepass123",
  "role": "business"
}
```

---

### Business
- **Endpoint:** `/api/businesses/`
- **Description:** Represents a business listing.

| Field            | Type    | Description                        |
|------------------|---------|------------------------------------|
| id               | int     | Unique business ID                 |
| owner            | int     | User ID of business owner          |
| name             | string  | Business name                      |
| slug             | string  | URL-friendly name (unique)         |
| description      | string  | Business description               |
| logo             | file    | Business logo image                |
| cover_image      | file    | Business cover image               |
| categories       | array   | Category IDs                       |
| tags             | array   | Tag IDs                            |
| established_date | date    | Business establishment date        |
| website          | string  | Business website URL               |
| phone            | string  | Business phone number              |
| email            | string  | Business email address             |
| views            | int     | View count                         |
| likes            | int     | Like count                         |
| is_verified      | boolean | Verification status                |
| status           | string  | active, suspended, pending         |
| created_at       | datetime| Creation timestamp                 |
| updated_at       | datetime| Last update timestamp              |

**Relationships:**
- `owner` is a User (user_type=business)
- `categories` and `tags` are many-to-many relationships
- Linked to BusinessLocation, BusinessHours, Staff, BusinessMedia, BusinessRating

**Example GET response:**
```json
{
  "id": 1,
  "owner": 2,
  "name": "Green Farms Ltd",
  "slug": "green-farms-ltd",
  "description": "Organic farming and fresh produce",
  "logo": "/media/business_logos/green_farms_logo.jpg",
  "cover_image": "/media/business_covers/green_farms_cover.jpg",
  "categories": [1, 3],
  "tags": [1, 2],
  "established_date": "2020-01-15",
  "website": "https://greenfarms.co.zw",
  "phone": "+263771234567",
  "email": "info@greenfarms.co.zw",
  "views": 150,
  "likes": 25,
  "is_verified": true,
  "status": "active",
  "created_at": "2024-01-10T10:00:00Z",
  "updated_at": "2024-07-17T12:00:00Z"
}
```

---

### Product
- **Endpoint:** `/api/products/`
- **Description:** Represents products listed by users.

| Field           | Type    | Description                        |
|-----------------|---------|------------------------------------|
| id              | int     | Unique product ID                  |
| category        | int     | Category ID                        |
| user            | int     | User ID (seller)                   |
| name            | string  | Product name                       |
| description     | string  | Product description                |
| price           | decimal | Product price                      |
| quantity        | int     | Available quantity                 |
| unit            | string  | Unit of measurement                |
| harvest_date    | date    | Harvest date (for agricultural)    |
| status          | string  | Product status                     |
| is_organic      | boolean | Organic certification              |
| is_featured     | boolean | Featured product flag              |
| type            | string  | Product type                       |
| image           | file    | Product image                      |
| video           | file    | Product video                      |
| location        | string  | Product location                   |
| is_opportunity  | boolean | Business opportunity flag          |
| sold_count      | int     | Number of units sold               |
| created_at      | datetime| Creation timestamp                 |
| updated_at      | datetime| Last update timestamp              |

**Relationships:**
- `category` links to Category
- `user` links to User
- Linked to ProductNegotiation

**Example GET response:**
```json
{
  "id": 1,
  "category": 1,
  "user": 2,
  "name": "Fresh Tomatoes",
  "description": "Organic red tomatoes, freshly harvested",
  "price": "15.00",
  "quantity": 100,
  "unit": "kg",
  "harvest_date": "2024-07-15",
  "status": "available",
  "is_organic": true,
  "is_featured": false,
  "type": "vegetables",
  "image": "/media/product_images/tomatoes.jpg",
  "video": null,
  "location": "Harare, Zimbabwe",
  "is_opportunity": false,
  "sold_count": 25,
  "created_at": "2024-07-10T08:00:00Z",
  "updated_at": "2024-07-17T12:00:00Z"
}
```

---

### ProductNegotiation
- **Endpoint:** `/api/negotiations/`
- **Description:** Represents price negotiations for products.

| Field           | Type    | Description                        |
|-----------------|---------|------------------------------------|
| id              | int     | Unique negotiation ID              |
| product         | int     | Product ID                         |
| buyer           | int     | User ID (buyer)                    |
| proposed_price  | decimal | Proposed price                     |
| status          | string  | pending, accepted, declined        |
| created_at      | datetime| Creation timestamp                 |
| updated_at      | datetime| Last update timestamp              |

**Relationships:**
- `product` links to Product
- `buyer` links to User

**Example GET response:**
```json
{
  "id": 1,
  "product": 1,
  "buyer": 3,
  "proposed_price": "12.50",
  "status": "pending",
  "created_at": "2024-07-17T10:00:00Z",
  "updated_at": "2024-07-17T10:00:00Z"
}
```

**Custom Actions:**
- `POST /api/negotiations/{id}/accept/` — Accept negotiation
- `POST /api/negotiations/{id}/decline/` — Decline negotiation

---

### Message
- **Endpoint:** `/api/messages/`
- **Description:** Represents direct messages between users.

| Field         | Type    | Description                        |
|---------------|---------|------------------------------------|
| id            | int     | Unique message ID                  |
| sender        | int     | User ID of sender                  |
| recipient     | int     | User ID of recipient               |
| business      | int     | Business ID (optional)             |
| subject       | string  | Message subject                    |
| body          | string  | Message body                       |
| is_read       | boolean | Whether message is read            |
| created_at    | datetime| Creation timestamp                 |
| attachment    | file    | Message attachment                 |
| thread        | int     | Message thread ID                  |

**Relationships:**
- `sender` and `recipient` are Users
- `business` links to Business (optional)
- `thread` links to MessageThread

**Example GET response:**
```json
{
  "id": 1,
  "sender": 1,
  "recipient": 2,
  "business": 1,
  "subject": "Product Inquiry",
  "body": "I'm interested in your tomatoes. Do you deliver?",
  "is_read": false,
  "created_at": "2024-07-17T11:00:00Z",
  "attachment": null,
  "thread": 1
}
```

---

### Notification
- **Endpoint:** `/api/notifications/`
- **Description:** Represents user notifications.

| Field            | Type    | Description                        |
|------------------|---------|------------------------------------|
| id               | int     | Unique notification ID             |
| users            | array   | User IDs to notify                 |
| is_active        | boolean | Whether notification is active     |
| notification_type| string  | new_listing, message, rating, etc. |
| title            | string  | Notification title                 |
| message          | string  | Notification message               |
| is_read          | boolean | Whether notification is read       |
| related_id       | int     | ID of related object               |
| created_at       | datetime| Creation timestamp                 |
| sent_at          | datetime| Sent timestamp                     |
| read_at          | datetime| Read timestamp                     |

**Relationships:**
- `users` is a many-to-many relationship with User

**Example GET response:**
```json
{
  "id": 1,
  "users": [1, 2, 3],
  "is_active": true,
  "notification_type": "new_listing",
  "title": "New Business Listing",
  "message": "Green Farms Ltd has been listed in Agriculture category.",
  "is_read": false,
  "related_id": 1,
  "created_at": "2024-07-17T12:00:00Z",
  "sent_at": "2024-07-17T12:00:00Z",
  "read_at": null
}
```

**Special Endpoints:**
- `GET /notifications/pull/` — Pull notifications for authenticated user
- `POST /notifications/push/` — Push notification to authenticated user

---

### Ad
- **Endpoint:** `/api/ads/`
- **Description:** Represents advertisement banners (public access).

| Field       | Type    | Description                |
|-------------|---------|----------------------------|
| id          | int     | Unique ad ID               |
| type        | string  | image or video             |
| title       | string  | Ad title                   |
| subtitle    | string  | Ad subtitle                |
| description | string  | Ad description             |
| button      | string  | Button text                |
| media       | string  | Media URL                  |
| link        | string  | Ad link URL                |
| is_active   | boolean | Whether ad is active       |
| created_at  | datetime| Creation timestamp         |
| updated_at  | datetime| Last update timestamp      |

**Example GET response:**
```json
{
  "id": 1,
  "type": "image",
  "title": "Special Offer",
  "subtitle": "20% off all organic products",
  "description": "Limited time offer on selected organic products",
  "button": "Shop Now",
  "media": "https://example.com/ad-image.jpg",
  "link": "https://example.com/special-offer",
  "is_active": true,
  "created_at": "2024-07-17T12:00:00Z",
  "updated_at": "2024-07-17T12:00:00Z"
}
```

---

## Advanced Features

### Business Management
- **Staff Management:** Assign staff members to businesses with specific permissions
- **Business Hours:** Set operating hours for each day of the week
- **Business Media:** Upload multiple images and videos for businesses
- **Business Ratings:** Allow customers to rate and review businesses
- **Staff Ratings:** Rate individual staff members

### Product Management
- **Product Negotiations:** Allow buyers to negotiate prices with sellers
- **Product Categories:** Organize products by categories and subcategories
- **Product Tags:** Add tags for better searchability
- **Product Media:** Upload images and videos for products

### Communication
- **Direct Messages:** Send private messages between users
- **Chat Rooms:** Create group conversations
- **Message Threads:** Organize conversations by topic
- **Notifications:** Real-time notifications for various events

### User Features
- **User Types:** Different roles (customer, business, staff)
- **KYC Verification:** Know Your Customer verification system
- **Wallet System:** Digital wallet for transactions
- **Training Points:** Gamification system
- **Favorites:** Save favorite businesses
- **Subscriptions:** Subscribe to categories or businesses

---

## Example Usage

### 1. Register a New User
```bash
curl -X POST http://127.0.0.1:8000/api/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "password": "securepass123",
    "role": "customer"
  }'
```

### 2. Obtain JWT Token (Login)
```bash
curl -X POST http://127.0.0.1:8000/api/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "password": "securepass123"
  }'
```

### 3. Create a Business
```bash
curl -X POST http://127.0.0.1:8000/api/businesses/ \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Green Farms Ltd",
    "description": "Organic farming and fresh produce",
    "phone": "+263771234567",
    "email": "info@greenfarms.co.zw",
    "categories": [1],
    "tags": [1, 2]
  }'
```

### 4. List Products
```bash
curl -H "Authorization: Bearer <your_jwt_token>" \
  http://127.0.0.1:8000/api/products/
```

### 5. Create a Product
```bash
curl -X POST http://127.0.0.1:8000/api/products/ \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "category": 1,
    "name": "Fresh Tomatoes",
    "description": "Organic red tomatoes",
    "price": "15.00",
    "quantity": 100,
    "unit": "kg",
    "is_organic": true
  }'
```

### 6. Propose a Negotiation
```bash
curl -X POST http://127.0.0.1:8000/api/negotiations/ \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "product": 1,
    "proposed_price": "12.50"
  }'
```

### 7. Accept a Negotiation
```bash
curl -X POST http://127.0.0.1:8000/api/negotiations/1/accept/ \
  -H "Authorization: Bearer <your_jwt_token>"
```

### 8. Send a Message
```bash
curl -X POST http://127.0.0.1:8000/api/messages/ \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "recipient": 2,
    "subject": "Product Inquiry",
    "body": "I\'m interested in your tomatoes. Do you deliver?"
  }'
```

### 9. Create a Chat Room
```bash
curl -X POST http://127.0.0.1:8000/api/chatrooms/ \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Product Discussion",
    "users": [1, 2, 3]
  }'
```

### 10. Pull Notifications
```bash
curl -H "Authorization: Bearer <your_jwt_token>" \
  http://127.0.0.1:8000/notifications/pull/
```

### 11. Get Public Ads
```bash
curl http://127.0.0.1:8000/api/ads/
```

---

## Tips for Beginners

- **All requests must include the correct Authorization header.**
- **Use the `/api/generate-api` web form** for a simple way to get a permanent token (superusers only).
- **If you get a 403 or 401 error,** check your token and permissions.
- **You can use tools like Postman, Insomnia, or curl** to test the API.
- **The admin panel** is available at `/admin/` for superusers to manage all data.
- **File uploads** require `multipart/form-data` content type.
- **Business owners** can manage their own businesses and staff.
- **Customers** can browse, negotiate, and purchase products.

---

## Notes
- All endpoints require authentication (JWT or permanent token) except registration and ads.
- No CSRF token is required for API requests.
- For file uploads (e.g., images), use `multipart/form-data`.
- Pagination, filtering, and search can be added as needed.
- The API supports real-time notifications and messaging.
- Business verification and KYC processes are built-in.

---

## Admin Panel
- Visit `/admin/` to manage all data via the Django admin interface (requires superuser login).
- You can also manage and delete permanent API tokens in the admin.

---

## Contact
For questions or support, contact the API maintainer. 