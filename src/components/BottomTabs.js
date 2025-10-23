import React from 'react';
import { View, Text, TouchableOpacity, Platform } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { StatusBar } from 'react-native';
export const TAB_KEYS = ['home', 'businesses', 'places', 'events', 'restaurants', 'account'];

export default function BottomTabs({ current, onChange }) {
  // Use a fixed bottom padding for safe area handling
  const bottomPadding = Platform.OS === 'android' ? 8 : 6;
  const tabs = [
    { key: 'home', label: 'Home', icon: 'home-outline', iconActive: 'home' },
    { key: 'businesses', label: 'Business', icon: 'briefcase-outline', iconActive: 'briefcase' },
    { key: 'places', label: 'Places', icon: 'map-outline', iconActive: 'map' },
    { key: 'events', label: 'Events', icon: 'calendar-outline', iconActive: 'calendar' },
    { key: 'restaurants', label: 'Restaurant', icon: 'restaurant-outline', iconActive: 'restaurant' },
    { key: 'account', label: 'Account', icon: 'person-circle-outline', iconActive: 'person-circle' },
  ];
  const [createPressed, setCreatePressed] = React.useState(false);
  return (
    <View style={{ 
      paddingBottom: bottomPadding, 
      minHeight: 56 + bottomPadding, 
      borderTopWidth: 1, 
      borderTopColor: '#e6e6e6', 
      backgroundColor: '#ffffff', 
      flexDirection: 'row', 
      elevation: 8, 
      shadowColor: '#000', 
      shadowOpacity: 0.06, 
      shadowRadius: 6, 
      shadowOffset: { width: 0, height: -2 }, 
      position: 'relative',
      paddingTop: 8
    }}>
      {tabs.map(tab => {
        const isActive = current === tab.key;
        return (
          <TouchableOpacity key={tab.key} onPress={() => onChange(tab.key)} style={{ flex: 1, alignItems: 'center', justifyContent: 'center', paddingVertical: 8 }}>
            <Ionicons name={isActive ? tab.iconActive : tab.icon} size={20} color={isActive ? '#0b0c10' : '#777777'} />
            <Text style={{ marginTop: 2, fontSize: 12, color: isActive ? '#0b0c10' : '#777777', fontWeight: isActive ? '700' : '500' }}>{tab.label}</Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}


