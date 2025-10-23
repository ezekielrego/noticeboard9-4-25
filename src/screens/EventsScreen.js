import React, { useState, useEffect, useRef } from 'react';
import { View, ActivityIndicator, Text, TouchableOpacity } from 'react-native';
import ListingsGrid from '../components/ListingsGrid';
import { listingsApi, getCachedListings, setCachedListings, CACHE_KEY_EVENTS } from '../services/api';
import { getLikesCount } from '../services/social';
import { mapListingsResponse } from '../utils/dataMapper';
import ErrorToast from '../components/ErrorToast';

import { loadSession } from '../services/auth';

export default function EventsScreen({ navigation, isAuthenticated, onNeedLogin }) {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const didInit = useRef(false);
  const [toastVisible, setToastVisible] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const [toastType, setToastType] = useState('error');
  const [hasShownNetworkToast, setHasShownNetworkToast] = useState(false);

  useEffect(() => {
    (async () => {
      const cached = await getCachedListings(CACHE_KEY_EVENTS);
      if (cached && cached.length) {
        setListings(cached);
        setLoading(false);
      }
      if (!didInit.current) {
        didInit.current = true;
        fetchEvents();
      }
    })();
  }, []);

  const fetchEvents = async () => {
    try {
      setLoading(true);
      setError(null);
      console.log('EventsScreen: Fetching events with postType=event');
      
      const pages = await Promise.allSettled([
        listingsApi.getListings({ postType: 'event', postsPerPage: 20, page: 1 }),
        listingsApi.getListings({ postType: 'event', postsPerPage: 20, page: 2 })
      ]);
      
      console.log('EventsScreen: API responses:', pages.map(p => ({
        status: p.status,
        value: p.status === 'fulfilled' ? p.value : p.reason
      })));
      
      const merged = [];
      for (const p of pages) {
        if (p.status === 'fulfilled') {
          const mapped = mapListingsResponse(p.value).listings || [];
          console.log('EventsScreen: Mapped listings from page:', mapped.length);
          merged.push(...mapped);
        } else {
          console.log('EventsScreen: Page request failed:', p.reason);
        }
      }
      // Deduplicate by id
      const seen = new Set();
      const unique = merged.filter(it => {
        const key = String(it.id || '');
        if (!key || seen.has(key)) return false;
        seen.add(key);
        return true;
      });
      
      console.log('EventsScreen: Total unique events found:', unique.length);
      
      // If no events found with postType=event, show a mix of places instead
      if (unique.length === 0) {
        console.log('EventsScreen: No events found with postType=event, showing mix of places instead...');
        
        try {
          // Fetch different types of places to create a diverse mix
          const placeTypes = [
            { postType: 'renthouse', postsPerPage: 10, page: 1 },
            { postType: 'listing', listing_cat: 'accommodation', postsPerPage: 10, page: 1 },
            { postType: 'listing', postsPerPage: 10, page: 1 }
          ];
          
          const placePages = await Promise.allSettled(
            placeTypes.map(params => listingsApi.getListings(params))
          );
          
          const allPlaces = [];
          for (const p of placePages) {
            if (p.status === 'fulfilled') {
              const mapped = mapListingsResponse(p.value).listings || [];
              allPlaces.push(...mapped);
            }
          }
          
          // Shuffle and take a mix of different places
          const shuffled = allPlaces.sort(() => Math.random() - 0.5);
          const mixedPlaces = shuffled.slice(0, 20); // Take up to 20 places
          
          console.log('EventsScreen: Showing', mixedPlaces.length, 'mixed places instead of events');
          
          if (mixedPlaces.length > 0) {
            // Stream in the mixed places
            let first = [];
            for (const item of mixedPlaces) {
              first.push(item);
              setListings([...first]);
              await new Promise(r => setTimeout(r, 0));
            }
            setCachedListings(CACHE_KEY_EVENTS, mixedPlaces);
            return;
          }
        } catch (altErr) {
          console.log('EventsScreen: Failed to fetch places as fallback:', altErr);
        }
      }
      
      // Stream in for smoother UI
      let first = [];
      for (const item of unique) {
        first.push(item);
        setListings([...first]);
        await new Promise(r => setTimeout(r, 0));
      }
      setCachedListings(CACHE_KEY_EVENTS, unique);
      try {
        const ids = unique.map(x => Number(x.id)).filter(Boolean);
        await Promise.allSettled(ids.map(id => getLikesCount(id)));
      } catch (_) {}
      
    } catch (err) {
      setError('Failed to load events');
      if (!hasShownNetworkToast) {
        setToastMessage('Poor or no network connection');
        setToastType('error');
        setToastVisible(true);
        setHasShownNetworkToast(true);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleItemPress = (item) => {
    navigation.navigate('PostDetail', { listingId: item.id, listing: item });
  };

  const handleLikePress = (listingId, action) => {
    if (action === 'comment') {
      const listing = listings.find(it => it.id === listingId);
      if (listing) {
        navigation.navigate('Comments', { listingId: listing.id, listingTitle: listing.title });
      }
    }
  };

  if (loading) {
    return (
      <View style={{ flex: 1, backgroundColor: '#f5f6fa' }}>
        <ListingsGrid 
          title="Events" 
          data={[]} 
          onPressItem={handleItemPress} 
          onLikePress={handleLikePress} 
          isAuthenticated={isAuthenticated} 
          onNeedLogin={(action) => onNeedLogin && onNeedLogin(action)} 
          showTrending={false}
          loading={true}
        />
      </View>
    );
  }

  if (error && (!listings || listings.length === 0)) {
    return (
      <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#f5f6fa', paddingHorizontal: 24 }}>
        <Text style={{ fontSize: 56, marginBottom: 12 }}>📡</Text>
        <Text style={{ fontSize: 18, fontWeight: '700', color: '#111827', marginBottom: 6 }}>
          No internet connection
        </Text>
        <Text style={{ fontSize: 14, color: '#6b7280', textAlign: 'center', marginBottom: 16 }}>
          Please check your network and try again.
        </Text>
        <TouchableOpacity onPress={() => fetchEvents()} activeOpacity={0.8}>
          <View style={{ backgroundColor: '#111827', paddingVertical: 10, paddingHorizontal: 16, borderRadius: 8 }}>
            <Text style={{ color: 'white', fontWeight: '600' }}>Retry</Text>
          </View>
        </TouchableOpacity>
      </View>
    );
  }

  // Show message when no events or places are found (but no error)
  if (!loading && (!listings || listings.length === 0)) {
    return (
      <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#f5f6fa', paddingHorizontal: 24 }}>
        <Text style={{ fontSize: 56, marginBottom: 12 }}>🎉</Text>
        <Text style={{ fontSize: 18, fontWeight: '700', color: '#111827', marginBottom: 6 }}>
          No events found
        </Text>
        <Text style={{ fontSize: 14, color: '#6b7280', textAlign: 'center', marginBottom: 16 }}>
          There are currently no events available. Check back later for new events!
        </Text>
        <TouchableOpacity onPress={() => fetchEvents()} activeOpacity={0.8}>
          <View style={{ backgroundColor: '#111827', paddingVertical: 10, paddingHorizontal: 16, borderRadius: 8 }}>
            <Text style={{ color: 'white', fontWeight: '600' }}>Refresh</Text>
          </View>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: '#f5f6fa' }}>
      <ListingsGrid title="Events" data={listings} onPressItem={handleItemPress} onLikePress={handleLikePress} isAuthenticated={isAuthenticated} onNeedLogin={(action) => onNeedLogin && onNeedLogin(action)} showTrending={false} />
      <ErrorToast visible={toastVisible} message={toastMessage} type={toastType} onHide={() => setToastVisible(false)} />
    </View>
  );
}


