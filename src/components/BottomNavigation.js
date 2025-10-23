import React from 'react';
import { View, Text, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

export default function BottomNavigation({ activeTab, onChangeTab }) {
  const tabs = [
    { key: 'home', label: 'Home', icon: 'home-outline', iconActive: 'home' },
    { key: 'businesses', label: 'Business', icon: 'briefcase-outline', iconActive: 'briefcase' },
    { key: 'places', label: 'Places', icon: 'map-outline', iconActive: 'map' },
    { key: 'events', label: 'Events', icon: 'calendar-outline', iconActive: 'calendar' },
    { key: 'restaurants', label: 'Restaurant', icon: 'restaurant-outline', iconActive: 'restaurant' },
    { key: 'account', label: 'Account', icon: 'person-circle-outline', iconActive: 'person-circle' },
  ];

  return (
    <View style={{ 
      flexDirection: 'row', 
      backgroundColor: '#0b0c10', 
      borderTopWidth: 1, 
      borderTopColor: 'rgba(255,255,255,0.1)',
      paddingHorizontal: 8,
      paddingBottom: 4,
      paddingTop: 4
    }}>
      {tabs.map(tab => {
        const isActive = activeTab === tab.key;
        return (
          <TouchableOpacity 
            key={tab.key} 
            onPress={() => onChangeTab && onChangeTab(tab.key)} 
            style={{ 
              flex: 1, 
              alignItems: 'center', 
              justifyContent: 'center', 
              paddingVertical: 4,
              paddingHorizontal: 4
            }}
          >
            <Ionicons 
              name={isActive ? tab.iconActive : tab.icon} 
              size={18} 
              color={isActive ? '#ffffff' : 'rgba(255,255,255,0.7)'} 
            />
            <Text style={{ 
              marginTop: 4, 
              fontSize: 10, 
              color: isActive ? '#ffffff' : 'rgba(255,255,255,0.7)', 
              fontWeight: isActive ? '700' : '500',
              textAlign: 'center'
            }}>
              {tab.label}
            </Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}
