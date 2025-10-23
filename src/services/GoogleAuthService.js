import * as AuthSession from 'expo-auth-session';
import * as Crypto from 'expo-crypto';
import { Platform } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { socialApi } from './api';
import { loginWithGoogle } from './auth';

const GOOGLE_CLIENT_ID = '18265153920-5fut4qadgraquo2iar2f2n3f2smb53gp.apps.googleusercontent.com';
const API_BASE_URL = __DEV__ 
  ? 'http://127.0.0.1:8000' 
  : 'https://api.noticeboard.co.zw';

class GoogleAuthService {
  constructor() {
    // Use Expo AuthSession redirect uri with custom scheme for production
    // This matches the documented setup in GOOGLE_AUTH_API_DOCUMENTATION.md
    // Use Expo's secure proxy for development, fallback to custom scheme for production
    this.redirectUri = AuthSession.makeRedirectUri({
      useProxy: __DEV__, // Use Expo proxy in development
      scheme: 'noticeboard',
      path: 'auth/google/callback',
    });
    // Debug: print redirect URI and environment info
    console.log('Auth config:', {
      redirectUri: this.redirectUri,
      isDev: __DEV__,
      clientId: GOOGLE_CLIENT_ID,
      useProxy: __DEV__
    });
  }

  async signInWithGoogle() {
    try {
      console.log('Starting Google authentication...');
      
      // Validate redirect URI security
      if (!this.redirectUri.startsWith('https://') && 
          !this.redirectUri.startsWith('exp://') &&
          !this.redirectUri.startsWith('noticeboard://')) {
        console.warn('Warning: Google OAuth 2.0 requires a secure redirect URI. Current URI:', this.redirectUri);
        console.warn('Add this exact URI to Google Cloud Console authorized redirect URIs');
      }

      // PKCE: create a code verifier and code challenge
      const codeVerifier = Array.from({ length: 128 })
        .map(() => Math.random().toString(36).slice(2))
        .join('')
        .slice(0, 128);

      // Get SHA256 hash as base64, then convert to base64url format
      let codeChallenge = await Crypto.digestStringAsync(
        Crypto.CryptoDigestAlgorithm.SHA256,
        codeVerifier,
        { encoding: Crypto.CryptoEncoding.BASE64 }
      );
      // Convert base64 to base64url (replace + with -, / with _, and remove padding)
      codeChallenge = codeChallenge
        .replace(/\+/g, '-')
        .replace(/\//g, '_')
        .replace(/=+$/, '');

      // Create an AuthRequest using Authorization Code flow (response_type=code)
      const request = new AuthSession.AuthRequest({
        clientId: GOOGLE_CLIENT_ID,
        scopes: ['openid', 'profile', 'email'],
        redirectUri: this.redirectUri,
        responseType: AuthSession.ResponseType.Code,
        // PKCE params
        codeChallenge,
        codeChallengeMethod: AuthSession.CodeChallengeMethod.S256,
        extraParams: {
          access_type: 'offline',
          prompt: 'consent',
        },
      });

      console.log('Prompting for Google authentication...');

      const result = await request.promptAsync({
        authorizationEndpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
      });

      console.log('Auth result:', result);

      if (result.type === 'success' && result.params.code) {
        // Exchange the authorization code for tokens (id_token) at Google's token endpoint
        const tokenResponse = await fetch('https://oauth2.googleapis.com/token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({
            client_id: GOOGLE_CLIENT_ID,
            grant_type: 'authorization_code',
            code: result.params.code,
            redirect_uri: this.redirectUri,
            code_verifier: codeVerifier,
          }).toString(),
        });

        const tokenData = await tokenResponse.json();
        console.log('Token response:', tokenData);

        if (tokenResponse.ok && tokenData.id_token) {
          // Send id_token to backend for verification and JWT exchange
          return await this.authenticateWithAPI(tokenData.id_token);
        }

        const errText = tokenData.error_description || tokenData.error || JSON.stringify(tokenData);
        throw new Error(`Failed to exchange code for token: ${errText}`);
      } else if (result.type === 'error') {
        throw new Error(`Authentication error: ${result.params?.error || result.error?.message || 'Unknown error'}`);
      } else if (result.type === 'cancel') {
        throw new Error('Authentication cancelled by user');
      }

      throw new Error('Google authentication failed');
    } catch (error) {
      console.error('Google Auth Error:', error);
      throw error;
    }
  }

  async getUserInfoFromGoogle(accessToken) {
    console.log('Getting user info from Google...');
    
    const response = await fetch('https://www.googleapis.com/oauth2/v2/userinfo', {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
      },
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('Failed to get user info:', errorText);
      throw new Error('Failed to get user info from Google');
    }

    const userInfo = await response.json();
    console.log('User info received:', userInfo);
    return userInfo;
  }

  async authenticateWithUserInfo(userInfo) {
    console.log('Authenticating with user info...');
    
    try {
      // Create a simple user object with the Google user info
      const userData = {
        id: userInfo.id,
        email: userInfo.email,
        display_name: userInfo.name,
        photo_url: userInfo.picture,
        auth_provider: 'google',
        email_verified: userInfo.verified_email,
        google_verified: true,
      };

      // Store the user session
      await this.storeUserSession(userData);
      
      return userData;
    } catch (error) {
      console.error('Failed to authenticate with user info:', error);
      throw error;
    }
  }

  async storeUserSession(userData) {
    try {
      // Store user data in AsyncStorage
      await AsyncStorage.setItem('nb_auth_user', JSON.stringify(userData));
      await AsyncStorage.setItem('nb_auth_token', 'google_authenticated');
      console.log('User session stored');
    } catch (error) {
      console.error('Failed to store user session:', error);
      throw error;
    }
  }

  async authenticateWithAPI(idToken) {
    console.log('Authenticating with Django API...');
    
    try {
      const result = await loginWithGoogle(idToken);
      
      if (result.status === 'success') {
        console.log('Authentication successful');
        return result.user;
      } else {
        throw new Error(result.message || 'Authentication failed');
      }
    } catch (error) {
      console.error('API authentication error:', error);
      throw error;
    }
  }

  async storeTokens(accessToken, refreshToken) {
    try {
      // Use the existing auth service to store tokens
      await AsyncStorage.setItem('nb_auth_token', accessToken);
      await AsyncStorage.setItem('nb_google_refresh_token', refreshToken);
      console.log('Tokens stored securely');
    } catch (error) {
      console.error('Failed to store tokens:', error);
      throw error;
    }
  }

  async getStoredTokens() {
    try {
      const accessToken = await AsyncStorage.getItem('nb_auth_token');
      const refreshToken = await AsyncStorage.getItem('nb_google_refresh_token');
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
      await AsyncStorage.removeItem('nb_auth_token');
      await AsyncStorage.removeItem('nb_google_refresh_token');
      console.log('User signed out successfully');
    } catch (error) {
      console.error('Sign out error:', error);
      throw error;
    }
  }
}

// Create singleton instance
const googleAuthService = new GoogleAuthService();

export default googleAuthService;
