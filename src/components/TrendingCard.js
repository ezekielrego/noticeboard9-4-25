import React, { useState, useEffect, useRef } from 'react';
import { View, Text, TouchableOpacity, ScrollView, ImageBackground, Dimensions, AppState, Linking } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { listingsApi, socialApi } from '../services/api';
import { mapListingsResponse, mapListingData } from '../utils/dataMapper';

const { width: screenWidth } = Dimensions.get('window');

const CARD_GAP = 8;
const CARD_WIDTH = Math.round(screenWidth * 0.75);

const TrendingCard = ({ onPressItem }) => {
  const [trendingListings, setTrendingListings] = useState([]);
  const [loading, setLoading] = useState(true);

  const trendingScrollRef = useRef(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const appState = useRef(AppState.currentState);

  useEffect(() => {
    fetchTrendingListings();

    const sub = AppState.addEventListener('change', (nextState) => {
      if (appState.current.match(/inactive|background/) && nextState === 'active') {
        fetchTrendingListings();
      }
      appState.current = nextState;
    });

    return () => {
      sub.remove();
    };
  }, []);

  useEffect(() => {
    if (!trendingListings || trendingListings.length === 0) return;

    const interval = setInterval(() => {
      setCurrentIndex((prev) => {
        const next = (prev + 1) % trendingListings.length;
        const offset = next * (CARD_WIDTH + CARD_GAP);
        if (trendingScrollRef.current) {
          trendingScrollRef.current.scrollTo({ x: offset, y: 0, animated: true });
        }
        return next;
      });
    }, 4000);

    return () => clearInterval(interval);
  }, [trendingListings]);


  const fetchTrendingListings = async () => {
    try {
      setLoading(true);

      // 1) Sponsored (premium) first — same as HomeScreen
      let premiumIds = new Set();
      let premiumItems = [];
      try {
        const premiumResponse = await socialApi.get('/premium');
        if (premiumResponse.data.status === 'success' && Array.isArray(premiumResponse.data.data)) {
          const premiumRaw = premiumResponse.data.data;

          const normalizeSingle = (listing) => {
            if (!listing) return null;
            try { const direct = mapListingData(listing); if (direct && direct.id) return direct; } catch(_){ }
            try { if (listing.data) { const d = mapListingData(listing.data); if (d && d.id) return d; } } catch(_){ }
            try { if (listing.post) { const p = mapListingData(listing.post); if (p && p.id) return p; } } catch(_){ }
            try {
              if (Array.isArray(listing.oResults) && listing.oResults[0]) { const a = mapListingData(listing.oResults[0]); if (a && a.id) return a; }
              if (listing.oResults && !Array.isArray(listing.oResults) && typeof listing.oResults === 'object') { const obj = mapListingData(listing.oResults); if (obj && obj.id) return obj; }
              if (Array.isArray(listing.results) && listing.results[0]) { const a = mapListingData(listing.results[0]); if (a && a.id) return a; }
              if (Array.isArray(listing.data) && listing.data[0]) { const a = mapListingData(listing.data[0]); if (a && a.id) return a; }
            } catch(_){ }
            return null;
          };

          const premiumPromises = premiumRaw.map(p => {
            const numericId = Number(p.id);
            if (Number.isFinite(numericId) && numericId > 0) {
              return listingsApi.getListingById(numericId).then(listing => normalizeSingle(listing)).catch(() => null);
            }
            const title = (p.title || '').trim();
            if (!title) return Promise.resolve(null);
            return listingsApi.searchListings(title)
              .then(resp => {
                const data = mapListingsResponse(resp);
                const exact = (data.listings || []).find(l => (l.title || '').trim().toLowerCase() === title.toLowerCase());
                return exact || null;
              })
              .catch(() => null);
          });

          const premiumResults = await Promise.allSettled(premiumPromises);
          premiumItems = premiumResults
            .map(r => (r.status === 'fulfilled' ? r.value : null))
            .filter(it => it && (typeof it.id === 'string' || Number.isFinite(Number(it.id))))
            .map(it => ({ ...it, isPremium: true }));

          premiumIds = new Set(
            premiumItems
              .map(it => Number(it.id))
              .filter(id => Number.isFinite(id) && id > 0)
          );
        }
      } catch(_){ }

      // 2) Fill with popular (non-premium), avoid duplicates
      const popularResp = await listingsApi.getListings({ postsPerPage: 20, sortBy: 'popular', page: 1 });
      const popularData = mapListingsResponse(popularResp);
      const popularList = (popularData.listings || []).filter(item => !premiumIds.has(Number(item.id)));

      // Combine, keep top 10
      const combined = [...premiumItems, ...popularList].slice(0, 10);
      setTrendingListings(combined);
    } catch (error) {
      setTrendingListings([]);
    } finally {
      setLoading(false);
    }
  };

  const getListingImage = (listing) => {
    if (listing.image) return listing.image;
    if (listing.oFeaturedImg?.large) return listing.oFeaturedImg.large;
    if (listing.oFeaturedImg?.medium) return listing.oFeaturedImg.medium;
    if (listing.coverImg) return listing.coverImg;
    return 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1600&h=900&fit=crop';
  };

  const onCallPress = (phone) => {
    if (!phone) return;
    const tel = `tel:${phone}`;
    Linking.openURL(tel).catch(() => {});
  };

  const renderTrendingItem = (listing, index) => (
    <TouchableOpacity
      key={listing.id ?? index}
      onPress={() => onPressItem && onPressItem(listing)}
      activeOpacity={0.9}
      style={{
        width: CARD_WIDTH,
        height: 160,
        marginHorizontal: CARD_GAP / 2,
        borderRadius: 8,
        overflow: 'hidden',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.1,
        shadowRadius: 3,
        elevation: 2,
      }}
    >
      <ImageBackground
        source={{ uri: getListingImage(listing) }}
        style={{ flex: 1, justifyContent: 'space-between', padding: 16 }}
        imageStyle={{ borderRadius: 8 }}
      >
        <View style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0,0,0,0.3)', borderRadius: 8 }} />

        {/* Header (title + location) */}
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', zIndex: 1 }}>
          <View style={{ flex: 1, paddingRight: 8 }}>
            <Text style={{ fontSize: 20, fontWeight: '700', color: '#ffffff' }} numberOfLines={1}>
              {String(listing.title || '').trim()}
            </Text>
            {!!listing.location && (
              <Text style={{ fontSize: 13, color: '#ffffff' }} numberOfLines={1}>
                {listing.location}
              </Text>
            )}
          </View>
          <Ionicons name="chevron-forward" size={20} color="#ffffff" />
        </View>

        
      </ImageBackground>
    </TouchableOpacity>
  );


  if (loading) {
    return (
      <View style={{ marginBottom: 12, marginTop: 8 }}>
        {/* Trending skeleton cards */}
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingLeft: 0, paddingRight: CARD_GAP / 2 }}>
          {[0, 1, 2].map(i => (
            <View key={i} style={{ width: CARD_WIDTH, height: 160, marginHorizontal: CARD_GAP / 2, borderRadius: 8, backgroundColor: '#e5e7eb' }} />
          ))}
        </ScrollView>
      </View>
    );
  }

  return (
    <View style={{ marginBottom: 12, marginTop: 8 }}>
      {/* Horizontal Scroll - auto scrolling, centered snapping */}
      <ScrollView
        ref={trendingScrollRef}
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={{ paddingLeft: 0, paddingRight: CARD_GAP / 2 }}
        decelerationRate="fast"
        snapToInterval={CARD_WIDTH + CARD_GAP}
        snapToAlignment="center"
        bounces={false}
        alwaysBounceHorizontal={false}
        overScrollMode="never"
      >
        {trendingListings.map(renderTrendingItem)}
      </ScrollView>
    </View>
  );
};

export default TrendingCard;