import React, { useState, useEffect } from 'react';
import { View, ActivityIndicator, Text, TouchableOpacity } from 'react-native';
import ListingsGrid from '../components/ListingsGrid';
// Comments moved to a dedicated screen
import ErrorToast from '../components/ErrorToast';
import UpdateModal from '../components/UpdateModal';
import { listingsApi, socialApi, getCachedListings, setCachedListings, CACHE_KEY_HOME, checkAppUpdate } from '../services/api';
import { getLikesCount } from '../services/social';
import { mapListingsResponse, mapListingData } from '../utils/dataMapper';

import { loadSession } from '../services/auth';

export default function HomeScreen({ navigation, onSearch, requireLogin, isAuthenticated }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [isSearching, setIsSearching] = useState(false);
  const [searchResults, setSearchResults] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  // Comments navigation now via screen
  const [toastVisible, setToastVisible] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const [toastType, setToastType] = useState('error');
  const [hasShownNetworkToast, setHasShownNetworkToast] = useState(false);
  
  // Update modal state
  const [updateModalVisible, setUpdateModalVisible] = useState(false);
  const [updateData, setUpdateData] = useState(null);
  const [hasCheckedForUpdate, setHasCheckedForUpdate] = useState(false);


  useEffect(() => {
    (async () => {
      const cached = await getCachedListings(CACHE_KEY_HOME);
      if (cached && cached.length) {
        setItems(cached);
        setLoading(false);
      }
      fetchListings();
      
      // Check for app updates on every app load
      checkForAppUpdate();
    })();
  }, []);

  const checkForAppUpdate = async () => {
    if (hasCheckedForUpdate) return;
    
    try {
      // Get current app version code - API requires an integer versionCode
      const versionCode = 1;
      const res = await checkAppUpdate(versionCode);
      if (res && res.hasUpdate) {
        // Show update popup - it will only show once per app session
        setUpdateData(res);
        setUpdateModalVisible(true);
      }
    } catch (error) {
      console.log('Failed to check for app update:', error);
      setHasCheckedForUpdate(true);
    }
  };

  const fetchListings = async (pageNum = 1) => {
    try {
      if (pageNum === 1) {
        // Only show spinner if we don't already have cached content
        if (items.length === 0) setLoading(true);
        setError(null);
      }
      
      let allListings = [];
      let premiumIds = new Set();

      // First, try to fetch premium listings
      try {
        const premiumResponse = await socialApi.get('/premium');
        if (premiumResponse.data.status === 'success' && Array.isArray(premiumResponse.data.data)) {
          const premiumRaw = premiumResponse.data.data;

          // Build promises preserving order: fetch details for numeric IDs, placeholders for name-only
          const normalizeSingle = (listing) => {
            if (!listing) return null;
            try {
              const direct = mapListingData(listing);
              if (direct && direct.id) return direct;
            } catch (_) {}
            try {
              if (listing.data) {
                const d = mapListingData(listing.data);
                if (d && d.id) return d;
              }
            } catch (_) {}
            try {
              if (listing.post) {
                const p = mapListingData(listing.post);
                if (p && p.id) return p;
              }
            } catch (_) {}
            try {
              if (Array.isArray(listing.oResults) && listing.oResults[0]) {
                const a = mapListingData(listing.oResults[0]);
                if (a && a.id) return a;
              }
              if (listing.oResults && !Array.isArray(listing.oResults) && typeof listing.oResults === 'object') {
                const obj = mapListingData(listing.oResults);
                if (obj && obj.id) return obj;
              }
              if (Array.isArray(listing.results) && listing.results[0]) {
                const a = mapListingData(listing.results[0]);
                if (a && a.id) return a;
              }
              if (Array.isArray(listing.data) && listing.data[0]) {
                const a = mapListingData(listing.data[0]);
                if (a && a.id) return a;
              }
            } catch (_) {}
            return null;
          };

          const premiumPromises = premiumRaw.map(p => {
            const numericId = Number(p.id);
            if (Number.isFinite(numericId) && numericId > 0) {
              return listingsApi.getListingById(numericId)
                .then(listing => normalizeSingle(listing))
                .catch(() => null);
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
          const premiumItems = premiumResults
            .map(r => (r.status === 'fulfilled' ? r.value : null))
            .filter(it => it && (typeof it.id === 'string' || Number.isFinite(Number(it.id))))
            .map(it => ({ ...it, isPremium: true }));

          premiumIds = new Set(
            premiumItems
              .map(it => Number(it.id))
              .filter(id => Number.isFinite(id) && id > 0)
          );

          allListings = premiumItems;
        }
      } catch (err) {
        // ignore premium errors
      }

      // Then fetch regular listings
      const response = await listingsApi.getListings({ 
        postType: 'listing', 
        postsPerPage: 20,
        page: pageNum
      });
      const data = mapListingsResponse(response);

      // Filter out premium listings from regular feed to avoid duplicates
      const regularListings = data.listings.filter(item => !premiumIds.has(Number(item.id)));
      
      // Combine premium + regular listings
      const combinedListings = [...allListings, ...regularListings];

      if (pageNum > 1) {
        // Append incrementally to keep UI responsive
        for (const item of combinedListings) {
          setItems(prev => {
            const combined = [...prev, item];
            const seen = new Set();
            return combined.filter(it => {
              const key = String(it?.id ?? '');
              if (!key || seen.has(key)) return false;
              seen.add(key);
              return true;
            });
          });
          await new Promise(r => setTimeout(r, 0));
        }
        try {
          const newPage = pageNum + 1;
          const has = data?.listings?.length > 0;
          setPage(newPage);
          setHasMore(Boolean(has));
        } catch (_) {}
      } else {
        setItems(combinedListings);
        setPage(2);
        setHasMore(Boolean(data?.listings?.length));
        // Cache for next app load
        setCachedListings(CACHE_KEY_HOME, combinedListings).catch(() => {});
      }
    } catch (err) {
      
      setError('Failed to load listings');
      if (!hasShownNetworkToast) {
        showToast('Poor or no network connection', 'error');
        setHasShownNetworkToast(true);
      }
    } finally {
      setLoading(false);
      setIsLoadingMore(false);
    }
  };

  const loadMore = () => {
    if (!hasMore || isSearching || isLoadingMore) return;
    setIsLoadingMore(true);
    fetchListings(page);
  };

  const handleItemPress = (item) => {
    navigation.navigate('PostDetail', { listingId: item.id, listing: item });
  };

  const handleLikePress = (listingId, action) => {
    if (action === 'comment') {
      const listing = items.find(it => it.id === listingId);
      if (listing) {
        navigation.navigate('Comments', { listingId: listing.id, listingTitle: listing.title });
      }
    }
  };

  const handleSearch = async (query) => {
    if (!query || !query.trim()) {
      setIsSearching(false);
      setSearchResults([]);
      setSearchQuery('');
      return;
    }

    setSearchQuery(query);
    setIsSearching(true);
    setLoading(true);
    setError(null);

    try {
      const response = await listingsApi.searchListings(query);
      const data = mapListingsResponse(response);
      setSearchResults(data.listings || []);
    } catch (err) {
      
      setError('Search failed');
      setSearchResults([]);
      showToast('Search failed. Please check your connection and try again.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const showToast = (message, type = 'error') => {
    setToastMessage(message);
    setToastType(type);
    setToastVisible(true);
  };

  // Wire up search to parent
  useEffect(() => {
    if (onSearch && typeof onSearch === 'function') {
      onSearch(handleSearch);
    }
  }, [onSearch]);

  const displayData = isSearching ? searchResults : items;
  const showNoResults = isSearching && searchResults.length === 0 && !loading;

  return (
    <View style={{ flex: 1, backgroundColor: '#f5f6fa' }}>
      {showNoResults ? (
        <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', paddingHorizontal: 20 }}>
          <Text style={{ fontSize: 48, marginBottom: 16 }}>🔍</Text>
          <Text style={{ fontSize: 18, fontWeight: '600', color: '#374151', marginBottom: 8 }}>
            No results found
          </Text>
          <Text style={{ fontSize: 14, color: '#6b7280', textAlign: 'center' }}>
            Try searching with different keywords or check your spelling
          </Text>
        </View>
      ) : (
        <ListingsGrid
          title={isSearching ? `Search results for "${searchQuery}"` : null}
          data={displayData}
          onPressItem={handleItemPress}
          onLikePress={handleLikePress}
          onLoadMore={isSearching ? null : loadMore}
          hasMore={isSearching ? false : hasMore}
          loading={loading || isLoadingMore}
          isAuthenticated={isAuthenticated}
          onNeedLogin={(action) => requireLogin && requireLogin(action)}
          showTrending={!isSearching}
        />
      )}

      <ErrorToast
        visible={toastVisible}
        message={toastMessage}
        type={toastType}
        onHide={() => setToastVisible(false)}
      />

      <UpdateModal
        visible={updateModalVisible}
        update={updateData}
        onClose={() => setUpdateModalVisible(false)}
        onUpdate={() => setUpdateModalVisible(false)}
      />
    </View>
  );
}



