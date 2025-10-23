import React, { useState, useEffect, useCallback, memo } from 'react';
import { View, Text, ActivityIndicator, FlatList } from 'react-native';
import { StatusBar } from 'react-native';
import ListingCard from './ListingCard';
import TrendingCard from './TrendingCard';

const chunkIntoRows = (items, columns = 2) => {
  const rows = [];
  for (let i = 0; i < items.length; i += columns) {
    rows.push(items.slice(i, i + columns));
  }
  return rows;
};

const ListingsGrid = memo(({ title, data, onPressItem, onLikePress, onLoadMore, hasMore, loading, isAuthenticated, onNeedLogin, showTrending = true }) => {
  const [displayedItems, setDisplayedItems] = useState([]);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const insets = { top: Math.max(0, (StatusBar.currentHeight || 0) - 35), bottom: 0, left: 0, right: 0 };

  useEffect(() => {
    setDisplayedItems(Array.isArray(data) ? data.filter(Boolean) : []);
  }, [data]);

  const handleEndReached = async () => {
    if (hasMore && !isLoadingMore && onLoadMore && displayedItems.length > 0) {
      setIsLoadingMore(true);
      try { await onLoadMore(); } finally { setIsLoadingMore(false); }
    }
  };

  const renderItem = useCallback(({ item }) => (
    <View style={{ width: '50%', paddingHorizontal: 4, marginBottom: 12 }}>
      <ListingCard 
        item={item} 
        onPress={onPressItem} 
        onLikePress={onLikePress}
        isAuthenticated={isAuthenticated}
        onNeedLogin={onNeedLogin}
      />
    </View>
  ), [onPressItem, onLikePress, isAuthenticated, onNeedLogin]);

  // Skeleton renderer
  const renderItemSkeleton = useCallback(({ index }) => (
    <View style={{ width: '50%', paddingHorizontal: 4, marginBottom: 12 }}>
      <View style={{ backgroundColor: '#ffffff', borderRadius: 12, overflow: 'hidden', borderWidth: 1, borderColor: '#f3f4f6' }}>
        <View style={{ height: 140, backgroundColor: '#e5e7eb' }} />
        <View style={{ padding: 10 }}>
          <View style={{ height: 12, backgroundColor: '#e5e7eb', borderRadius: 6, marginBottom: 8, width: '80%' }} />
          <View style={{ height: 10, backgroundColor: '#e5e7eb', borderRadius: 6, width: '60%' }} />
        </View>
      </View>
    </View>
  ), []);

  const keyExtractor = useCallback((item, index) => `${item?.id ?? 'i'}-${index}`, []);

  const isSkeleton = loading && displayedItems.length === 0;
  const skeletonData = isSkeleton ? Array.from({ length: 6 }, (_, i) => ({ id: `skeleton-${i}` })) : [];

  // Convert to 2-column layout via numColumns
  return (
    <View style={{ marginTop: 0 }}>
      {!!title && (
        <Text style={{ fontSize: 16, fontWeight: '700', color: '#111827', marginHorizontal: 12, marginBottom: 8 }}>{title}</Text>
      )}
      <FlatList
        contentContainerStyle={{ paddingHorizontal: 0, paddingTop: 0, paddingBottom: Math.max(48, 28 + insets.bottom + 12), marginTop: 0 }}
        style={{ marginTop: 0 }}
        ListHeaderComponentStyle={{ margin: 0, padding: 0 }}
        bounces={false}
        alwaysBounceVertical={false}
        overScrollMode="never"
        contentInsetAdjustmentBehavior="never"
        data={isSkeleton ? skeletonData : displayedItems}
        renderItem={isSkeleton ? renderItemSkeleton : renderItem}
        keyExtractor={keyExtractor}
        numColumns={2}
        onEndReachedThreshold={0.4}
        onEndReached={handleEndReached}
        ListHeaderComponent={showTrending ? (
          <View style={{ marginTop: 0 }}>
            <TrendingCard onPressItem={onPressItem} />
          </View>
        ) : null}
        ListFooterComponent={(
          <View style={{ alignItems: 'center', paddingVertical: 20 }}>
            {hasMore && (isLoadingMore || loading) && displayedItems.length > 0 ? (
              <ActivityIndicator size="small" color="#0b0c10" />
            ) : null}
          </View>
        )}
      />
    </View>
  );
});

export default ListingsGrid;
