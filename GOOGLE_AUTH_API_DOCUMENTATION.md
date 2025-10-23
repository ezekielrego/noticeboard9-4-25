# Google Authentication API Documentation

## Overview

This documentation provides comprehensive guidance for implementing Google OAuth authentication in your React Native Expo app that connects to the Noticeboard API.

## Table of Contents

1. [Setup Requirements](#setup-requirements)
2. [Google Cloud Console Configuration](#google-cloud-console-configuration)
3. [React Native Expo Implementation](#react-native-expo-implementation)
4. [API Endpoints](#api-endpoints)
5. [Authentication Flow](#authentication-flow)
6. [Error Handling](#error-handling)
7. [Security Considerations](#security-considerations)
8. [Testing](#testing)
9. [Troubleshooting](#troubleshooting)

## Setup Requirements

### Backend Configuration

The Django API has been configured with the following Google OAuth endpoints:

- **Base URL**: `https://api.noticeboard.co.zw` (production) or `http://127.0.0.1:8000` (development)
- **Google Auth Endpoint**: `POST /auth/google`
- **Token Refresh**: `POST /auth/refresh`
- **User Profile**: `GET /auth/profile`

### Environment Variables

Add these to your Django `.env` file:

```env
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
```

## Google Cloud Console Configuration

### 1. Create OAuth 2.0 Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project or create a new one
3. Navigate to **APIs & Services > Credentials**
4. Click **Create Credentials > OAuth 2.0 Client ID**
5. Select **Mobile application** as the application type

### 2. Configure Redirect URIs

Add these redirect URIs to your OAuth client:

#### Development URLs:
```
exp://127.0.0.1:19000/--/
exp://192.168.1.100:19000/--/  (your local IP)
exp://localhost:19000/--/
```

#### Production URLs:
```
noticeboard://auth/google/callback
https://noticeboard.co.zw/auth/google/callback
```

### 3. Get Your Client ID

Copy the **Client ID** from the OAuth 2.0 client configuration. This will be used in your React Native app.

## React Native Expo Implementation

### 1. Install Dependencies

```bash
npx expo install expo-auth-session expo-crypto
```

### 2. Configure App.json

Add the following to your `app.json`:

```json
{
  "expo": {
    "scheme": "noticeboard",
    "web": {
      "redirect": "https://noticeboard.co.zw/auth/google/callback"
    }
  }
}
```

### 3. Google Authentication Service

Create a new file `services/GoogleAuthService.js`:

```javascript
import * as AuthSession from 'expo-auth-session';
import * as Crypto from 'expo-crypto';
import { Platform } from 'react-native';

const GOOGLE_CLIENT_ID = 'your_google_client_id_here';
const API_BASE_URL = __DEV__ 
  ? 'http://127.0.0.1:8000' 
  : 'https://api.noticeboard.co.zw';

class GoogleAuthService {
  constructor() {
    this.redirectUri = AuthSession.makeRedirectUri({
      scheme: 'noticeboard',
      path: 'auth/google/callback'
    });
  }

  async signInWithGoogle() {
    try {
      // Create code challenge for PKCE
      const codeChallenge = await Crypto.digestStringAsync(
        Crypto.CryptoDigestAlgorithm.SHA256,
        'noticeboard_code_challenge',
        { encoding: Crypto.CryptoEncoding.BASE64URL }
      );

      // Configure Google OAuth request
      const request = new AuthSession.AuthRequest({
        clientId: GOOGLE_CLIENT_ID,
        scopes: ['openid', 'profile', 'email'],
        redirectUri: this.redirectUri,
        responseType: AuthSession.ResponseType.Code,
        codeChallenge,
        codeChallengeMethod: AuthSession.CodeChallengeMethod.S256,
        extraParams: {
          access_type: 'offline',
        },
      });

      // Start authentication
      const result = await request.promptAsync({
        authorizationEndpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
      });

      if (result.type === 'success') {
        // Exchange authorization code for ID token
        const tokenResponse = await this.exchangeCodeForToken(result.params.code);
        
        if (tokenResponse.id_token) {
          // Authenticate with your Django API
          return await this.authenticateWithAPI(tokenResponse.id_token);
        }
      }

      throw new Error('Google authentication failed');
    } catch (error) {
      console.error('Google Auth Error:', error);
      throw error;
    }
  }

  async exchangeCodeForToken(code) {
    const tokenUrl = 'https://oauth2.googleapis.com/token';
    
    const response = await fetch(tokenUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams({
        client_id: GOOGLE_CLIENT_ID,
        code,
        grant_type: 'authorization_code',
        redirect_uri: this.redirectUri,
        code_verifier: 'noticeboard_code_challenge',
      }),
    });

    if (!response.ok) {
      throw new Error('Failed to exchange code for token');
    }

    return await response.json();
  }

  async authenticateWithAPI(idToken) {
    const response = await fetch(`${API_BASE_URL}/auth/google`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        id_token: idToken,
      }),
    });

    const data = await response.json();

    if (data.status === 'success') {
      // Store tokens securely
      await this.storeTokens(data.access_token, data.refresh_token);
      return data.user;
    } else {
      throw new Error(data.message || 'Authentication failed');
    }
  }

  async storeTokens(accessToken, refreshToken) {
    // Use secure storage (expo-secure-store recommended)
    const SecureStore = require('expo-secure-store').default;
    
    await SecureStore.setItemAsync('access_token', accessToken);
    await SecureStore.setItemAsync('refresh_token', refreshToken);
  }

  async getStoredTokens() {
    const SecureStore = require('expo-secure-store').default;
    
    const accessToken = await SecureStore.getItemAsync('access_token');
    const refreshToken = await SecureStore.getItemAsync('refresh_token');
    
    return { accessToken, refreshToken };
  }

  async refreshAccessToken() {
    try {
      const { refreshToken } = await this.getStoredTokens();
      
      if (!refreshToken) {
        throw new Error('No refresh token available');
      }

      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          refresh_token: refreshToken,
        }),
      });

      const data = await response.json();

      if (data.status === 'success') {
        await this.storeTokens(data.access_token, refreshToken);
        return data.access_token;
      } else {
        throw new Error(data.message || 'Token refresh failed');
      }
    } catch (error) {
      console.error('Token refresh error:', error);
      throw error;
    }
  }

  async getAuthenticatedUser() {
    try {
      const { accessToken } = await this.getStoredTokens();
      
      if (!accessToken) {
        return null;
      }

      const response = await fetch(`${API_BASE_URL}/auth/profile`, {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
        },
      });

      if (response.status === 401) {
        // Token expired, try to refresh
        const newAccessToken = await this.refreshAccessToken();
        
        // Retry with new token
        const retryResponse = await fetch(`${API_BASE_URL}/auth/profile`, {
          headers: {
            'Authorization': `Bearer ${newAccessToken}`,
          },
        });

        const retryData = await retryResponse.json();
        return retryData.status === 'success' ? retryData.user : null;
      }

      const data = await response.json();
      return data.status === 'success' ? data.user : null;
    } catch (error) {
      console.error('Get user error:', error);
      return null;
    }
  }

  async signOut() {
    const SecureStore = require('expo-secure-store').default;
    
    await SecureStore.deleteItemAsync('access_token');
    await SecureStore.deleteItemAsync('refresh_token');
  }
}

export default new GoogleAuthService();
```

### 4. Usage in Components

```javascript
import React, { useState, useEffect } from 'react';
import { View, Text, TouchableOpacity, Alert } from 'react-native';
import GoogleAuthService from '../services/GoogleAuthService';

export default function LoginScreen() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Check if user is already authenticated
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    try {
      const authenticatedUser = await GoogleAuthService.getAuthenticatedUser();
      if (authenticatedUser) {
        setUser(authenticatedUser);
      }
    } catch (error) {
      console.error('Auth check error:', error);
    }
  };

  const handleGoogleSignIn = async () => {
    try {
      setLoading(true);
      const userData = await GoogleAuthService.signInWithGoogle();
      setUser(userData);
      Alert.alert('Success', 'Signed in successfully!');
    } catch (error) {
      Alert.alert('Error', error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSignOut = async () => {
    try {
      await GoogleAuthService.signOut();
      setUser(null);
      Alert.alert('Success', 'Signed out successfully!');
    } catch (error) {
      Alert.alert('Error', error.message);
    }
  };

  if (user) {
    return (
      <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
        <Text>Welcome, {user.display_name}!</Text>
        <Text>Email: {user.email}</Text>
        <TouchableOpacity onPress={handleSignOut}>
          <Text>Sign Out</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
      <TouchableOpacity 
        onPress={handleGoogleSignIn}
        disabled={loading}
        style={{ 
          backgroundColor: '#4285F4', 
          padding: 15, 
          borderRadius: 8 
        }}
      >
        <Text style={{ color: 'white' }}>
          {loading ? 'Signing in...' : 'Sign in with Google'}
        </Text>
      </TouchableOpacity>
    </View>
  );
}
```

## API Endpoints

### 1. Google Authentication

**Endpoint**: `POST /auth/google`

**Request Body**:
```json
{
  "id_token": "google_id_token_string"
}
```

**Response** (Success):
```json
{
  "status": "success",
  "message": "Authentication successful",
  "user": {
    "id": 123,
    "email": "user@example.com",
    "display_name": "John Doe",
    "photo_url": "https://lh3.googleusercontent.com/...",
    "auth_provider": "google",
    "email_verified": true,
    "google_verified": true,
    "created_at": "2024-01-01T00:00:00Z"
  },
  "access_token": "jwt_access_token",
  "refresh_token": "jwt_refresh_token"
}
```

**Response** (Error):
```json
{
  "status": "error",
  "message": "Invalid Google ID token"
}
```

### 2. Token Refresh

**Endpoint**: `POST /auth/refresh`

**Request Body**:
```json
{
  "refresh_token": "jwt_refresh_token"
}
```

**Response** (Success):
```json
{
  "status": "success",
  "message": "Token refreshed successfully",
  "access_token": "new_jwt_access_token"
}
```

### 3. Get User Profile

**Endpoint**: `GET /auth/profile`

**Headers**:
```
Authorization: Bearer jwt_access_token
```

**Response** (Success):
```json
{
  "status": "success",
  "message": "Profile retrieved successfully",
  "user": {
    "id": 123,
    "email": "user@example.com",
    "display_name": "John Doe",
    "photo_url": "https://lh3.googleusercontent.com/...",
    "auth_provider": "google",
    "email_verified": true,
    "google_verified": true,
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

## Authentication Flow

```mermaid
sequenceDiagram
    participant App as React Native App
    participant Google as Google OAuth
    participant API as Django API
    participant DB as Database

    App->>Google: 1. Initiate OAuth flow
    Google->>App: 2. Return authorization code
    App->>Google: 3. Exchange code for ID token
    Google->>App: 4. Return ID token
    App->>API: 5. Send ID token to /auth/google
    API->>Google: 6. Verify ID token
    Google->>API: 7. Return user info
    API->>DB: 8. Create/update user
    DB->>API: 9. Return user data
    API->>App: 10. Return JWT tokens + user data
    App->>App: 11. Store tokens securely
```

## Error Handling

### Common Error Responses

| Status Code | Error Message | Description |
|-------------|---------------|-------------|
| 400 | ID token is required | Missing id_token in request |
| 400 | Invalid Google ID token | Token verification failed |
| 400 | Invalid JSON payload | Malformed request body |
| 401 | Token expired | Access token has expired |
| 401 | Invalid token | Token is invalid or malformed |
| 500 | Google OAuth not configured | Missing GOOGLE_CLIENT_ID |
| 500 | Authentication failed | Server error during auth |

### Error Handling in React Native

```javascript
const handleApiError = (error, response) => {
  if (response?.status === 401) {
    // Token expired, try to refresh
    return GoogleAuthService.refreshAccessToken();
  } else if (response?.status === 400) {
    // Bad request, show user-friendly message
    throw new Error('Invalid request. Please try again.');
  } else {
    // Server error or network error
    throw new Error('Something went wrong. Please try again later.');
  }
};
```

## Security Considerations

### 1. Token Storage
- Use `expo-secure-store` for storing tokens
- Never store tokens in AsyncStorage or plain text
- Implement token rotation

### 2. Network Security
- Always use HTTPS in production
- Implement certificate pinning for production apps
- Validate SSL certificates

### 3. Token Validation
- Verify JWT tokens on every API request
- Implement proper token expiration handling
- Use refresh tokens for seamless user experience

### 4. Google OAuth Security
- Verify ID tokens server-side
- Use PKCE (Proof Key for Code Exchange)
- Implement proper redirect URI validation

## Testing

### 1. Development Testing

```bash
# Test with local development server
API_BASE_URL=http://127.0.0.1:8000

# Test Google OAuth flow
# 1. Use exp://127.0.0.1:19000/--/ as redirect URI
# 2. Test on physical device for better OAuth experience
```

### 2. Production Testing

```bash
# Test with production server
API_BASE_URL=https://api.noticeboard.co.zw

# Test with production redirect URIs
# 1. Use noticeboard://auth/google/callback
# 2. Test on production builds
```

### 3. API Testing with cURL

```bash
# Test Google authentication endpoint
curl -X POST https://api.noticeboard.co.zw/auth/google \
  -H "Content-Type: application/json" \
  -d '{"id_token": "your_google_id_token_here"}'

# Test token refresh
curl -X POST https://api.noticeboard.co.zw/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "your_refresh_token_here"}'

# Test user profile
curl -X GET https://api.noticeboard.co.zw/auth/profile \
  -H "Authorization: Bearer your_access_token_here"
```

## Troubleshooting

### Common Issues

#### 1. "Invalid redirect URI" Error
**Solution**: Ensure your redirect URIs in Google Cloud Console match exactly:
- Development: `exp://127.0.0.1:19000/--/`
- Production: `noticeboard://auth/google/callback`

#### 2. "Google OAuth not configured" Error
**Solution**: Add `GOOGLE_CLIENT_ID` to your Django `.env` file:
```env
GOOGLE_CLIENT_ID=your_actual_client_id_here
```

#### 3. Token Refresh Fails
**Solution**: Check if refresh token is stored correctly and not expired (30 days).

#### 4. Network Errors in Development
**Solution**: Ensure your device and computer are on the same network for local testing.

#### 5. "Invalid token type" Error
**Solution**: Ensure you're using the correct token type (access vs refresh).

### Debug Mode

Enable debug logging in your React Native app:

```javascript
// Add to your GoogleAuthService
const DEBUG = __DEV__;

if (DEBUG) {
  console.log('Redirect URI:', this.redirectUri);
  console.log('Google Client ID:', GOOGLE_CLIENT_ID);
  console.log('API Base URL:', API_BASE_URL);
}
```

### Support

For additional support:
1. Check the Django server logs for detailed error messages
2. Verify Google Cloud Console configuration
3. Test with different devices and network conditions
4. Ensure all environment variables are set correctly

## Migration Guide

### From Email Authentication to Google OAuth

If you have existing users with email authentication, the system will automatically:

1. **Link Accounts**: If a user signs in with Google using an email that already exists, the system will link the Google account to the existing user
2. **Preserve Data**: All existing user data (likes, comments, etc.) will be preserved
3. **Update Provider**: The user's `auth_provider` will be updated to 'google'

### Database Changes

The following fields have been added to the `NoticeUser` model:
- `google_id`: Unique Google user identifier
- `auth_provider`: 'email' or 'google'
- `google_verified`: Boolean indicating Google verification status
- `email_verified`: Boolean indicating email verification status

---

**Last Updated**: January 2025
**Version**: 1.0.0
















// React Native Google Authentication Implementation Example
// This file provides a complete working example for implementing Google OAuth in your React Native Expo app

import React, { useState, useEffect } from 'react';
import { 
  View, 
  Text, 
  TouchableOpacity, 
  Alert, 
  StyleSheet, 
  Image,
  ActivityIndicator,
  SafeAreaView 
} from 'react-native';
import * as AuthSession from 'expo-auth-session';
import * as Crypto from 'expo-crypto';
import * as SecureStore from 'expo-secure-store';

// Configuration
const GOOGLE_CLIENT_ID = 'your_google_client_id_here.apps.googleusercontent.com';
const API_BASE_URL = __DEV__ 
  ? 'http://127.0.0.1:8000' 
  : 'https://api.noticeboard.co.zw';

// Google Authentication Service
class GoogleAuthService {
  constructor() {
    this.redirectUri = AuthSession.makeRedirectUri({
      scheme: 'noticeboard',
      path: 'auth/google/callback'
    });
  }

  async signInWithGoogle() {
    try {
      console.log('Starting Google authentication...');
      console.log('Redirect URI:', this.redirectUri);

      // Create code challenge for PKCE
      const codeChallenge = await Crypto.digestStringAsync(
        Crypto.CryptoDigestAlgorithm.SHA256,
        'noticeboard_code_challenge',
        { encoding: Crypto.CryptoEncoding.BASE64URL }
      );

      // Configure Google OAuth request
      const request = new AuthSession.AuthRequest({
        clientId: GOOGLE_CLIENT_ID,
        scopes: ['openid', 'profile', 'email'],
        redirectUri: this.redirectUri,
        responseType: AuthSession.ResponseType.Code,
        codeChallenge,
        codeChallengeMethod: AuthSession.CodeChallengeMethod.S256,
        extraParams: {
          access_type: 'offline',
        },
      });

      console.log('Prompting for Google authentication...');
      
      // Start authentication
      const result = await request.promptAsync({
        authorizationEndpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
      });

      console.log('Auth result:', result);

      if (result.type === 'success') {
        console.log('Authorization successful, exchanging code for token...');
        
        // Exchange authorization code for ID token
        const tokenResponse = await this.exchangeCodeForToken(result.params.code);
        
        if (tokenResponse.id_token) {
          console.log('ID token received, authenticating with API...');
          
          // Authenticate with your Django API
          return await this.authenticateWithAPI(tokenResponse.id_token);
        }
      } else if (result.type === 'error') {
        throw new Error(`Authentication error: ${result.error?.message || 'Unknown error'}`);
      } else if (result.type === 'cancel') {
        throw new Error('Authentication cancelled by user');
      }

      throw new Error('Google authentication failed');
    } catch (error) {
      console.error('Google Auth Error:', error);
      throw error;
    }
  }

  async exchangeCodeForToken(code) {
    console.log('Exchanging authorization code for token...');
    
    const tokenUrl = 'https://oauth2.googleapis.com/token';
    
    const response = await fetch(tokenUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams({
        client_id: GOOGLE_CLIENT_ID,
        code,
        grant_type: 'authorization_code',
        redirect_uri: this.redirectUri,
        code_verifier: 'noticeboard_code_challenge',
      }),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('Token exchange failed:', errorText);
      throw new Error('Failed to exchange code for token');
    }

    const tokenData = await response.json();
    console.log('Token exchange successful');
    return tokenData;
  }

  async authenticateWithAPI(idToken) {
    console.log('Authenticating with Django API...');
    
    const response = await fetch(`${API_BASE_URL}/auth/google`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        id_token: idToken,
      }),
    });

    const data = await response.json();
    console.log('API response:', data);

    if (data.status === 'success') {
      console.log('Authentication successful, storing tokens...');
      
      // Store tokens securely
      await this.storeTokens(data.access_token, data.refresh_token);
      return data.user;
    } else {
      throw new Error(data.message || 'Authentication failed');
    }
  }

  async storeTokens(accessToken, refreshToken) {
    try {
      await SecureStore.setItemAsync('access_token', accessToken);
      await SecureStore.setItemAsync('refresh_token', refreshToken);
      console.log('Tokens stored securely');
    } catch (error) {
      console.error('Failed to store tokens:', error);
      throw error;
    }
  }

  async getStoredTokens() {
    try {
      const accessToken = await SecureStore.getItemAsync('access_token');
      const refreshToken = await SecureStore.getItemAsync('refresh_token');
      return { accessToken, refreshToken };
    } catch (error) {
      console.error('Failed to retrieve tokens:', error);
      return { accessToken: null, refreshToken: null };
    }
  }

  async refreshAccessToken() {
    try {
      const { refreshToken } = await this.getStoredTokens();
      
      if (!refreshToken) {
        throw new Error('No refresh token available');
      }

      console.log('Refreshing access token...');

      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          refresh_token: refreshToken,
        }),
      });

      const data = await response.json();

      if (data.status === 'success') {
        await this.storeTokens(data.access_token, refreshToken);
        console.log('Access token refreshed successfully');
        return data.access_token;
      } else {
        throw new Error(data.message || 'Token refresh failed');
      }
    } catch (error) {
      console.error('Token refresh error:', error);
      throw error;
    }
  }

  async getAuthenticatedUser() {
    try {
      const { accessToken } = await this.getStoredTokens();
      
      if (!accessToken) {
        return null;
      }

      console.log('Getting authenticated user...');

      const response = await fetch(`${API_BASE_URL}/auth/profile`, {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
        },
      });

      if (response.status === 401) {
        console.log('Token expired, attempting refresh...');
        
        // Token expired, try to refresh
        const newAccessToken = await this.refreshAccessToken();
        
        // Retry with new token
        const retryResponse = await fetch(`${API_BASE_URL}/auth/profile`, {
          headers: {
            'Authorization': `Bearer ${newAccessToken}`,
          },
        });

        const retryData = await retryResponse.json();
        return retryData.status === 'success' ? retryData.user : null;
      }

      const data = await response.json();
      return data.status === 'success' ? data.user : null;
    } catch (error) {
      console.error('Get user error:', error);
      return null;
    }
  }

  async signOut() {
    try {
      await SecureStore.deleteItemAsync('access_token');
      await SecureStore.deleteItemAsync('refresh_token');
      console.log('User signed out successfully');
    } catch (error) {
      console.error('Sign out error:', error);
      throw error;
    }
  }
}

// Create singleton instance
const googleAuthService = new GoogleAuthService();

// Main Login Component
export default function GoogleAuthExample() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);

  useEffect(() => {
    // Check if user is already authenticated on app start
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    try {
      console.log('Checking authentication status...');
      const authenticatedUser = await googleAuthService.getAuthenticatedUser();
      if (authenticatedUser) {
        setUser(authenticatedUser);
        console.log('User is authenticated:', authenticatedUser.display_name);
      } else {
        console.log('No authenticated user found');
      }
    } catch (error) {
      console.error('Auth check error:', error);
    } finally {
      setInitializing(false);
    }
  };

  const handleGoogleSignIn = async () => {
    try {
      setLoading(true);
      console.log('Starting Google sign in...');
      
      const userData = await googleAuthService.signInWithGoogle();
      setUser(userData);
      
      Alert.alert(
        'Success', 
        `Welcome, ${userData.display_name}!`,
        [{ text: 'OK' }]
      );
    } catch (error) {
      console.error('Sign in error:', error);
      Alert.alert(
        'Sign In Failed', 
        error.message || 'An error occurred during sign in',
        [{ text: 'OK' }]
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSignOut = async () => {
    try {
      await googleAuthService.signOut();
      setUser(null);
      Alert.alert(
        'Success', 
        'You have been signed out successfully',
        [{ text: 'OK' }]
      );
    } catch (error) {
      console.error('Sign out error:', error);
      Alert.alert(
        'Error', 
        'Failed to sign out. Please try again.',
        [{ text: 'OK' }]
      );
    }
  };

  // Show loading screen while checking authentication
  if (initializing) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#4285F4" />
          <Text style={styles.loadingText}>Checking authentication...</Text>
        </View>
      </SafeAreaView>
    );
  }

  // Show user profile if authenticated
  if (user) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.profileContainer}>
          <Text style={styles.welcomeText}>Welcome!</Text>
          
          {user.photo_url && (
            <Image 
              source={{ uri: user.photo_url }} 
              style={styles.profileImage}
            />
          )}
          
          <Text style={styles.userName}>{user.display_name}</Text>
          <Text style={styles.userEmail}>{user.email}</Text>
          
          <View style={styles.userInfo}>
            <Text style={styles.infoText}>
              Provider: {user.auth_provider}
            </Text>
            <Text style={styles.infoText}>
              Email Verified: {user.email_verified ? 'Yes' : 'No'}
            </Text>
            <Text style={styles.infoText}>
              Google Verified: {user.google_verified ? 'Yes' : 'No'}
            </Text>
          </View>
          
          <TouchableOpacity 
            style={styles.signOutButton}
            onPress={handleSignOut}
          >
            <Text style={styles.signOutButtonText}>Sign Out</Text>
          </TouchableOpacity>
        </View>
      </SafeAreaView>
    );
  }

  // Show login screen if not authenticated
  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.loginContainer}>
        <Text style={styles.title}>Noticeboard App</Text>
        <Text style={styles.subtitle}>Sign in to continue</Text>
        
        <TouchableOpacity 
          style={[styles.googleButton, loading && styles.disabledButton]}
          onPress={handleGoogleSignIn}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="white" />
          ) : (
            <>
              <Text style={styles.googleButtonText}>Sign in with Google</Text>
            </>
          )}
        </TouchableOpacity>
        
        <Text style={styles.debugText}>
          Debug Info:{'\n'}
          API URL: {API_BASE_URL}{'\n'}
          Redirect URI: {googleAuthService.redirectUri}
        </Text>
      </View>
    </SafeAreaView>
  );
}

// Styles
const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: '#666',
  },
  profileContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  welcomeText: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
    color: '#333',
  },
  profileImage: {
    width: 100,
    height: 100,
    borderRadius: 50,
    marginBottom: 16,
  },
  userName: {
    fontSize: 20,
    fontWeight: '600',
    marginBottom: 8,
    color: '#333',
  },
  userEmail: {
    fontSize: 16,
    color: '#666',
    marginBottom: 20,
  },
  userInfo: {
    backgroundColor: 'white',
    padding: 16,
    borderRadius: 8,
    marginBottom: 20,
    width: '100%',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  infoText: {
    fontSize: 14,
    color: '#666',
    marginBottom: 4,
  },
  signOutButton: {
    backgroundColor: '#dc3545',
    paddingHorizontal: 32,
    paddingVertical: 12,
    borderRadius: 8,
  },
  signOutButtonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: '600',
  },
  loginContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    marginBottom: 8,
    color: '#333',
  },
  subtitle: {
    fontSize: 16,
    color: '#666',
    marginBottom: 40,
  },
  googleButton: {
    backgroundColor: '#4285F4',
    paddingHorizontal: 32,
    paddingVertical: 16,
    borderRadius: 8,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minWidth: 200,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  disabledButton: {
    opacity: 0.6,
  },
  googleButtonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 8,
  },
  debugText: {
    marginTop: 40,
    fontSize: 12,
    color: '#999',
    textAlign: 'center',
    fontFamily: 'monospace',
  },
});

// Export the service for use in other components
export { googleAuthService };
