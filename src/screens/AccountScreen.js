import React, { useState, useEffect } from 'react';
import { 
  View, 
  Text, 
  TouchableOpacity, 
  ScrollView, 
  Switch, 
  Alert,
  Image,
  StyleSheet 
} from 'react-native';
import { Linking } from 'react-native';
import { StatusBar } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { loadSession, clearSession } from '../services/auth';
import { useTheme } from '../contexts/ThemeContext';
import { checkAppUpdate } from '../services/api';

export default function AccountScreen({ navigation }) {
  const insets = { top: Math.max(0, (StatusBar.currentHeight || 0) - 35), bottom: 0, left: 0, right: 0 };
  const { isDarkMode, toggleTheme, colors } = useTheme();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [appVersion, setAppVersion] = useState('1.0.1'); // Default fallback
  const [accountFeatures, setAccountFeatures] = useState({ paymentEnabled: false, claimEnabled: false });

  useEffect(() => {
    loadUserData();
  }, []);

  const loadUserData = async () => {
    try {
      const { user: userData } = await loadSession();
      setUser(userData);
      
      // Fetch current app version from API
      try {
        console.log('Attempting to fetch app version from API...');
        // API requires an integer versionCode parameter - use current app version code
        const versionData = await checkAppUpdate(1);
        console.log('Version API response:', versionData);
        
        if (versionData) {
          // The API returns the version in the update object
          const version = versionData.update?.version || versionData.version;
          if (version) {
            setAppVersion(version);
            console.log('Successfully set app version to:', version);
          } else {
            console.log('No version field found in API response');
          }
        }
      } catch (versionError) {
        console.log('Failed to fetch app version from API:', versionError.message);
        console.log('API Error details:', {
          status: versionError.response?.status,
          data: versionError.response?.data,
          url: versionError.config?.url
        });
        // Keep default version if API fails
      }

      // Fetch account features (payment and claim listing)
      try {
        console.log('Attempting to fetch account features...');
        const featuresResponse = await fetch('https://noticeapi.noticeboard.co.zw/account/features', {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${userData?.token || ''}`
          }
        });
        
        if (featuresResponse.ok) {
          const featuresData = await featuresResponse.json();
          console.log('Account features response:', featuresData);
          setAccountFeatures({
            paymentEnabled: featuresData.paymentEnabled || false,
            claimEnabled: featuresData.claimEnabled || false
          });
        } else {
          console.log('Account features API not available or error:', featuresResponse.status);
        }
      } catch (featuresError) {
        console.log('Failed to fetch account features:', featuresError.message);
        // Keep default values (both false) if API fails
      }
    } catch (error) {
      console.error('Error loading user data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    Alert.alert(
      'Logout',
      'Are you sure you want to logout?',
      [
        { text: 'Cancel', style: 'cancel' },
        { 
          text: 'Logout', 
          style: 'destructive',
          onPress: async () => {
            await clearSession();
            // Call the logout callback to reset app state
            navigation.logout && navigation.logout();
          }
        }
      ]
    );
  };

  const handlePayment = () => {
    if (!user?.token) {
      Alert.alert('Authentication Required', 'Please log in to access payment features.');
      return;
    }
    
    // Navigate to payment webview with user token and type
    navigation.navigate('WebView', { 
      url: `https://noticeapi.noticeboard.co.zw/payment?user_token=${user.token}&type=payment`,
      title: 'Payment'
    });
  };

  const handleClaimListing = () => {
    if (!user?.token) {
      Alert.alert('Authentication Required', 'Please log in to access claim features.');
      return;
    }
    
    // Navigate to claim listing webview with user token and type
    navigation.navigate('WebView', { 
      url: `https://noticeapi.noticeboard.co.zw/claim?user_token=${user.token}&type=claim`,
      title: 'Claim Listing'
    });
  };


  const AccountItem = ({ icon, title, subtitle, onPress, rightComponent, showArrow = true }) => (
    <TouchableOpacity 
      style={[styles.accountItem, { backgroundColor: colors.surface, borderBottomColor: colors.borderLight }]} 
      onPress={onPress}
      disabled={!onPress}
    >
      <View style={styles.accountItemLeft}>
        <View style={[styles.iconContainer, { backgroundColor: colors.surfaceSecondary }]}>
          <Ionicons name={icon} size={20} color={colors.text} />
        </View>
        <View style={styles.textContainer}>
          <Text style={[styles.itemTitle, { color: colors.text }]}>{title}</Text>
          {subtitle && <Text style={[styles.itemSubtitle, { color: colors.textSecondary }]}>{subtitle}</Text>}
        </View>
      </View>
      <View style={styles.accountItemRight}>
        {rightComponent || (showArrow && <Ionicons name="chevron-forward" size={16} color={colors.textSecondary} />)}
      </View>
    </TouchableOpacity>
  );

  const SectionHeader = ({ title }) => (
    <Text style={[styles.sectionHeader, { color: colors.textSecondary, backgroundColor: colors.surfaceSecondary }]}>{title}</Text>
  );

  if (loading) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <View style={styles.loadingContainer}>
          <Text style={[styles.loadingText, { color: colors.textSecondary }]}>Loading...</Text>
        </View>
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {/* Profile Header */}
        <View style={[styles.profileHeader, { backgroundColor: colors.surface }]}>
          <View style={[styles.avatarContainer, { backgroundColor: '#0b0c10' }]}>
            <Ionicons name="person" size={36} color="#ffffff" />
          </View>
          <Text style={[styles.userName, { color: colors.text }]}>
            {user?.displayName || 'User'}
          </Text>
          <Text style={[styles.userEmail, { color: colors.textSecondary }]}>
            {user?.email || 'user@example.com'}
          </Text>
        </View>

        {/* Become author CTA */}
        <View style={{ paddingHorizontal: 20, marginBottom: 8 }}>
          <TouchableOpacity onPress={() => {
            // Navigate to create tab by setting activeTab
            if (navigation.setActiveTab) {
              navigation.setActiveTab('create');
            } else {
              // Fallback: navigate to WebView if setActiveTab not available
              navigation.navigate && navigation.navigate('WebView', { url: 'https://noticeboard.co.zw', title: 'Become an Author' });
            }
          }} style={{ backgroundColor: '#0b0c10', borderRadius: 10, alignItems: 'center', justifyContent: 'center', paddingVertical: 12 }}>
            <Text style={{ color: '#ffffff', fontWeight: '700' }}>Become an author and create a listing</Text>
          </TouchableOpacity>
        </View>

        {/* Account Settings */}
        <View style={styles.section}>
          <SectionHeader title="Account" />
          <AccountItem 
            icon="person-outline" 
            title="Profile" 
            subtitle="Edit your profile information"
            onPress={async () => {
              const { token } = await loadSession();
              if (!token) { navigation?.requireLogin && navigation.requireLogin('account'); return; }
              navigation.navigate && navigation.navigate('EditProfile');
            }}
          />
          
          {/* Dark mode toggle removed */}
        </View>

        {/* App Settings */}
        {/* <View style={styles.section}>
          <SectionHeader title="App Settings" /> */}
          {/* <AccountItem 
            icon="moon-outline" 
            title="Dark Mode" 
            subtitle="Switch between light and dark themes"
            rightComponent={
              <Switch
                value={isDarkMode}
                onValueChange={toggleTheme}
                trackColor={{ false: '#e5e7eb', true: '#3b82f6' }}
                thumbColor={isDarkMode ? '#ffffff' : '#f3f4f6'}
              />
            }
            showArrow={false}
          /> */}
          {/* <AccountItem 
            icon="notifications-outline" 
            title="Notifications" 
            subtitle="Manage your notification preferences"
            onPress={() => Alert.alert('Notifications', 'Notification settings coming soon!')}
          /> */}
          {/* <AccountItem 
            icon="language-outline" 
            title="Language" 
            subtitle="English"
            onPress={() => Alert.alert('Language', 'Language selection coming soon!')}
          /> */}
        {/* </View> */}

        {/* Payment & Claim Listing */}
        {(accountFeatures.paymentEnabled || accountFeatures.claimEnabled) && (
          <View style={styles.section}>
            <SectionHeader title="Account Services" />
            {accountFeatures.paymentEnabled && (
              <AccountItem 
                icon="card-outline" 
                title="Payment" 
                subtitle="Manage your payments and billing"
                onPress={handlePayment}
              />
            )}
            {accountFeatures.claimEnabled && (
              <AccountItem 
                icon="business-outline" 
                title="Claim Listing" 
                subtitle="Claim ownership of your business listing"
                onPress={handleClaimListing}
              />
            )}
          </View>
        )}

        {/* Support */}
        <View style={styles.section}>
          <SectionHeader title="Support" />
          <AccountItem 
            icon="help-circle-outline" 
            title="Help & Support" 
            subtitle="Get help and contact support"
            onPress={() => navigation.navigate && navigation.navigate('HelpSupport')}
          />
          <AccountItem 
            icon="document-text-outline" 
            title="Terms of Service" 
            subtitle="Read our terms and conditions"
            onPress={() => Linking.openURL('https://noticeapi.noticeboard.co.zw/terms').catch(() => {})}
          />
          <AccountItem 
            icon="shield-checkmark-outline" 
            title="Privacy Policy" 
            subtitle="Learn about our privacy practices"
            onPress={() => Linking.openURL('https://noticeapi.noticeboard.co.zw/help-privacy').catch(() => {})}
          />
        </View>

        {/* About */}
        <View style={styles.section}>
          <SectionHeader title="About" />
          <AccountItem 
            icon="information-circle-outline" 
            title="App Version" 
            subtitle={appVersion}
            showArrow={false}
          />
          
        </View>

        {/* Logout */}
        <View style={styles.section}>
          <TouchableOpacity 
            style={[styles.logoutButton, { backgroundColor: colors.surface, borderColor: colors.error }]} 
            onPress={handleLogout}
          >
            <Ionicons name="log-out-outline" size={20} color={colors.error} />
            <Text style={[styles.logoutText, { color: colors.error }]}>Logout</Text>
          </TouchableOpacity>
        </View>

        <View style={{ height: 20 }} />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollView: {
    flex: 1,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    fontSize: 16,
  },
  profileHeader: {
    alignItems: 'center',
    paddingVertical: 32,
    paddingHorizontal: 20,
    marginBottom: 8,
  },
  avatarContainer: {
    width: 80,
    height: 80,
    borderRadius: 40,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 16,
  },
  avatar: {
    width: 50,
    height: 50,
  },
  userName: {
    fontSize: 24,
    fontWeight: '700',
    marginBottom: 4,
  },
  userEmail: {
    fontSize: 16,
  },
  section: {
    marginBottom: 8,
  },
  sectionHeader: {
    fontSize: 13,
    fontWeight: '600',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  accountItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingVertical: 16,
    borderBottomWidth: 1,
  },
  accountItemLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  iconContainer: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  textContainer: {
    flex: 1,
  },
  itemTitle: {
    fontSize: 16,
    fontWeight: '500',
    marginBottom: 2,
  },
  itemSubtitle: {
    fontSize: 14,
  },
  accountItemRight: {
    marginLeft: 12,
  },
  logoutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 16,
    marginHorizontal: 20,
    borderRadius: 12,
    borderWidth: 1,
  },
  logoutText: {
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 8,
  },
});
