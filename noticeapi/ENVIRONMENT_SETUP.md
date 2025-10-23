# Environment Setup Guide

## Django Backend Environment Variables

Create a `.env` file in your Django project root with the following variables:

```env
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your_google_client_id_here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret_here

# Database Configuration (if using MySQL in production)
# DATABASE_URL=mysql://username:password@localhost:3306/database_name

# Email Configuration
EMAIL_HOST=mail.noticeboard.co.zw
EMAIL_PORT=465
EMAIL_USE_SSL=true
EMAIL_USE_TLS=false
EMAIL_HOST_USER=verify@noticeboard.co.zw
EMAIL_HOST_PASSWORD=your_email_password
DEFAULT_FROM_EMAIL=Noticeboard Zimbabwe <verify@noticeboard.co.zw>

# PayNow Configuration (if using)
PAYNOW_INTEGRATION_ID=your_paynow_integration_id
PAYNOW_INTEGRATION_KEY=your_paynow_integration_key

# Security
SECRET_KEY=your_django_secret_key_here
DEBUG=True  # Set to False in production
```

## React Native App Configuration

### 1. App.json Configuration

```json
{
  "expo": {
    "name": "Noticeboard App",
    "slug": "noticeboard-app",
    "version": "1.0.0",
    "orientation": "portrait",
    "icon": "./assets/icon.png",
    "userInterfaceStyle": "light",
    "splash": {
      "image": "./assets/splash.png",
      "resizeMode": "contain",
      "backgroundColor": "#ffffff"
    },
    "assetBundlePatterns": [
      "**/*"
    ],
    "ios": {
      "supportsTablet": true,
      "bundleIdentifier": "com.noticeboard.app"
    },
    "android": {
      "adaptiveIcon": {
        "foregroundImage": "./assets/adaptive-icon.png",
        "backgroundColor": "#FFFFFF"
      },
      "package": "com.noticeboard.app"
    },
    "web": {
      "favicon": "./assets/favicon.png",
      "redirect": "https://noticeboard.co.zw/auth/google/callback"
    },
    "scheme": "noticeboard",
    "plugins": [
      "expo-secure-store"
    ]
  }
}
```

### 2. Environment Configuration

Create a `config.js` file in your React Native app:

```javascript
// config.js
const config = {
  development: {
    API_BASE_URL: 'http://127.0.0.1:8000',
    GOOGLE_CLIENT_ID: 'your_google_client_id_here.apps.googleusercontent.com',
    DEBUG: true,
  },
  production: {
    API_BASE_URL: 'https://api.noticeboard.co.zw',
    GOOGLE_CLIENT_ID: 'your_google_client_id_here.apps.googleusercontent.com',
    DEBUG: false,
  },
};

const environment = __DEV__ ? 'development' : 'production';

export default config[environment];
```

### 3. Package.json Dependencies

```json
{
  "dependencies": {
    "expo": "~49.0.0",
    "expo-auth-session": "~5.0.0",
    "expo-crypto": "~12.0.0",
    "expo-secure-store": "~12.0.0",
    "react": "18.2.0",
    "react-native": "0.72.0"
  }
}
```

## Google Cloud Console Setup

### 1. Create OAuth 2.0 Client ID

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Google+ API
4. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Select **Mobile application**
6. Add your package name: `com.noticeboard.app`
7. Add your SHA-1 certificate fingerprint (for Android)

### 2. Configure OAuth Consent Screen

1. Go to **OAuth consent screen**
2. Choose **External** user type
3. Fill in required information:
   - App name: Noticeboard App
   - User support email: your-email@noticeboard.co.zw
   - Developer contact: your-email@noticeboard.co.zw
4. Add scopes: `email`, `profile`, `openid`
5. Add test users (for development)

### 3. Authorized Redirect URIs

Add these redirect URIs to your OAuth client:

**Development:**
```
exp://127.0.0.1:19000/--/
exp://192.168.1.100:19000/--/
exp://localhost:19000/--/
```

**Production:**
```
noticeboard://auth/google/callback
https://noticeboard.co.zw/auth/google/callback
```

## Testing Configuration

### 1. Development Testing

```bash
# Start Django development server
python manage.py runserver

# Start Expo development server
npx expo start

# Test on physical device
npx expo start --tunnel
```

### 2. Production Testing

```bash
# Build for production
npx expo build:android
npx expo build:ios

# Test with production API
API_BASE_URL=https://api.noticeboard.co.zw
```

## Security Checklist

### Backend Security
- [ ] Set `DEBUG=False` in production
- [ ] Use strong `SECRET_KEY`
- [ ] Configure proper CORS settings
- [ ] Use HTTPS in production
- [ ] Set up proper database permissions
- [ ] Configure email authentication
- [ ] Set up SSL certificates

### Frontend Security
- [ ] Use `expo-secure-store` for token storage
- [ ] Implement certificate pinning (production)
- [ ] Validate all API responses
- [ ] Handle network errors gracefully
- [ ] Implement proper error boundaries
- [ ] Use HTTPS for all API calls

### Google OAuth Security
- [ ] Verify ID tokens server-side
- [ ] Use PKCE for mobile apps
- [ ] Validate redirect URIs
- [ ] Implement proper token rotation
- [ ] Monitor OAuth usage
- [ ] Set up proper scopes

## Troubleshooting

### Common Issues

1. **"Invalid redirect URI"**
   - Check Google Cloud Console redirect URIs
   - Ensure exact match with app configuration

2. **"Google OAuth not configured"**
   - Verify `GOOGLE_CLIENT_ID` in Django settings
   - Check environment variables are loaded

3. **"Token expired"**
   - Implement proper token refresh logic
   - Check token expiration times

4. **Network errors**
   - Verify API base URL
   - Check network connectivity
   - Ensure CORS is configured

### Debug Commands

```bash
# Check Django settings
python manage.py shell
>>> from django.conf import settings
>>> print(settings.GOOGLE_CLIENT_ID)

# Test API endpoints
curl -X POST http://127.0.0.1:8000/auth/google \
  -H "Content-Type: application/json" \
  -d '{"id_token": "test_token"}'

# Check Expo configuration
npx expo config
```

## Deployment Checklist

### Backend Deployment
- [ ] Set up production database
- [ ] Configure environment variables
- [ ] Set up SSL certificates
- [ ] Configure web server (nginx/Apache)
- [ ] Set up process manager (PM2/systemd)
- [ ] Configure logging
- [ ] Set up monitoring
- [ ] Configure backups

### Frontend Deployment
- [ ] Build production app
- [ ] Test on multiple devices
- [ ] Configure app store metadata
- [ ] Set up crash reporting
- [ ] Configure analytics
- [ ] Test offline functionality
- [ ] Verify push notifications

---

**Note**: Replace all placeholder values (like `your_google_client_id_here`) with your actual configuration values.
