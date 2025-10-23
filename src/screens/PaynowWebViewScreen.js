import React, { useState, useEffect } from 'react';
import { View, Text, TouchableOpacity, ActivityIndicator, Alert } from 'react-native';
import { WebView } from 'react-native-webview';
import { Ionicons } from '@expo/vector-icons';
import { socialApi } from '../services/api';

export default function PaynowWebViewScreen({ route, navigation }) {
  const { listingId, packageId } = route?.params || {};
  const [checkoutUrl, setCheckoutUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    console.log('PaynowWebViewScreen mounted with params:', { listingId, packageId });
    createCheckout();
  }, []);

  const createCheckout = async () => {
    console.log('=== SIMPLE CHECKOUT URL CREATION ===');
    console.log('Listing ID:', listingId);
    console.log('Package ID:', packageId);
    
    // Just create the URL directly - let backend handle everything
    const checkoutUrl = `${socialApi.defaults.baseURL}/payments/checkout/${listingId}/`;
    console.log('Direct checkout URL:', checkoutUrl);
    
    setLoading(false);
    setCheckoutUrl(checkoutUrl);
  };

  const handleWebViewNavigationStateChange = (navState) => {
    // Handle navigation changes - you can add logic here to detect success/failure
    const { url } = navState;
    
    console.log('WebView navigation changed to:', url);
    
    // Check if the user has been redirected to a success page
    if (url.includes('/success') || url.includes('/completed')) {
      console.log('Payment completed successfully');
      Alert.alert(
        'Payment Successful',
        'Your payment has been completed successfully!',
        [
          {
            text: 'OK',
            onPress: () => navigation?.goBack?.()
          }
        ]
      );
    }
    
    // Check if the user has been redirected to a failure page
    if (url.includes('/failed') || url.includes('/error')) {
      console.log('Payment failed');
      Alert.alert(
        'Payment Failed',
        'Your payment could not be completed. Please try again.',
        [
          {
            text: 'OK',
            onPress: () => navigation?.goBack?.()
          }
        ]
      );
    }
  };

  if (loading) {
    console.log('Rendering loading screen...');
    return (
      <View style={{ flex: 1, backgroundColor: '#ffffff', justifyContent: 'center', alignItems: 'center' }}>
        <ActivityIndicator size="large" color="#0b0c10" />
        <Text style={{ marginTop: 16, fontSize: 16, color: '#6b7280' }}>Setting up payment...</Text>
        <Text style={{ marginTop: 8, fontSize: 12, color: '#9ca3af' }}>
          Listing ID: {listingId || 'None'}
        </Text>
      </View>
    );
  }

  if (error) {
    console.log('Rendering error screen:', error);
    return (
      <View style={{ flex: 1, backgroundColor: '#ffffff', justifyContent: 'center', alignItems: 'center', padding: 20 }}>
        <Ionicons name="alert-circle" size={48} color="#ef4444" />
        <Text style={{ fontSize: 18, fontWeight: '600', color: '#111827', marginTop: 16, textAlign: 'center' }}>
          Payment Setup Failed
        </Text>
        <Text style={{ fontSize: 14, color: '#6b7280', marginTop: 8, textAlign: 'center' }}>
          {error}
        </Text>
        <TouchableOpacity
          onPress={createCheckout}
          style={{
            backgroundColor: '#0b0c10',
            paddingHorizontal: 24,
            paddingVertical: 12,
            borderRadius: 8,
            marginTop: 20
          }}
        >
          <Text style={{ color: '#ffffff', fontWeight: '600' }}>Try Again</Text>
        </TouchableOpacity>
        <TouchableOpacity
          onPress={() => navigation?.goBack?.()}
          style={{
            backgroundColor: 'transparent',
            paddingHorizontal: 24,
            paddingVertical: 12,
            borderRadius: 8,
            marginTop: 12,
            borderWidth: 1,
            borderColor: '#d1d5db'
          }}
        >
          <Text style={{ color: '#6b7280', fontWeight: '600' }}>Go Back</Text>
        </TouchableOpacity>
      </View>
    );
  }

  console.log('Rendering main screen with checkoutUrl:', checkoutUrl);
  return (
    <View style={{ flex: 1, backgroundColor: '#ffffff' }}>
      {/* Header with back button */}
      <View style={{
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: 12,
        paddingVertical: 10,
        borderBottomWidth: 1,
        borderBottomColor: '#e5e7eb'
      }}>
        <TouchableOpacity
          onPress={() => navigation?.goBack && navigation.goBack()}
          style={{ padding: 6 }}
        >
          <Ionicons name="chevron-back" size={24} color="#0b0c10" />
        </TouchableOpacity>
        <Text numberOfLines={1} style={{
          marginLeft: 6,
          fontSize: 16,
          fontWeight: '700',
          color: '#0b0c10',
          flex: 1
        }}>
          Complete Payment
        </Text>
      </View>

      {/* WebView */}
      {checkoutUrl ? (
        <WebView
          source={{ uri: checkoutUrl }}
          onNavigationStateChange={handleWebViewNavigationStateChange}
          startInLoadingState
          setSupportMultipleWindows={false}
          style={{ flex: 1 }}
          originWhitelist={["*"]}
          allowsInlineMediaPlayback
          mediaPlaybackRequiresUserAction={false}
        />
      ) : (
        <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', padding: 20 }}>
          <Text style={{ fontSize: 16, color: '#6b7280', textAlign: 'center' }}>
            No checkout URL available
          </Text>
        </View>
      )}
    </View>
  );
}
