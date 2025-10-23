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
