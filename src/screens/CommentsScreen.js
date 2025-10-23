import React, { useEffect, useState, useRef } from 'react';
import { View, Text, FlatList, ActivityIndicator, TouchableOpacity, TextInput, KeyboardAvoidingView, Platform, Keyboard, Modal, Alert } from 'react-native';
import { StatusBar } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { getComments, addComment } from '../services/social';
import { ensureGuestIdentity, setGuestName, loadSession } from '../services/auth';

export default function CommentsScreen({ route, navigation }) {
  const insets = { top: Math.max(0, (StatusBar.currentHeight || 0) - 35), bottom: 0, left: 0, right: 0 };
  const { listingId, listingTitle } = route.params || {};
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [nextCursor, setNextCursor] = useState(null);
  const [hasMore, setHasMore] = useState(true);
  const flatListRef = useRef(null);
  const [keyboardHeight, setKeyboardHeight] = useState(0);
  const [showNamePrompt, setShowNamePrompt] = useState(false);
  const [nameInput, setNameInput] = useState('');

  useEffect(() => {
    navigation.setOptions?.({ headerShown: false });
    loadComments();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [listingId]);

  useEffect(() => {
    const showSub = Keyboard.addListener('keyboardDidShow', (e) => {
      setKeyboardHeight(e.endCoordinates?.height || 0);
    });
    const hideSub = Keyboard.addListener('keyboardDidHide', () => setKeyboardHeight(0));
    return () => { showSub.remove(); hideSub.remove(); };
  }, []);

  const loadComments = async (cursor = null) => {
    if (!listingId || loading) return;
    setLoading(true);
    try {
      const { comments: newComments, nextCursor: newNextCursor } = await getComments(listingId, cursor, 20);
      setComments(cursor ? [...comments, ...newComments] : newComments);
      setNextCursor(newNextCursor);
      setHasMore(!!newNextCursor);
    } catch (e) {
      // noop
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitComment = async () => {
    if (!newComment.trim() || submitting || !listingId) return;
    // If user is not logged in, optionally prompt for a guest username first
    const { token } = await loadSession();
    if (!token) {
      const { guestName } = await ensureGuestIdentity();
      if (!guestName || guestName.startsWith('Guest-')) {
        setNameInput('');
        setShowNamePrompt(true);
        return;
      }
    }
    setSubmitting(true);
    try {
      const comment = await addComment(listingId, newComment.trim());
      setComments(prev => [comment, ...prev]);
      setNewComment('');
      setTimeout(() => flatListRef.current?.scrollToOffset({ offset: 0, animated: true }), 100);
    } catch (e) {
      Alert.alert('Error', e?.message || 'Failed to add comment');
    } finally {
      setSubmitting(false);
    }
  };

  const renderItem = ({ item }) => (
    <View style={{ flexDirection: 'row', marginBottom: 16 }}>
      <View style={{ width: 36, height: 36, borderRadius: 18, backgroundColor: '#3b82f6', justifyContent: 'center', alignItems: 'center', marginRight: 12 }}>
        <Text style={{ color: '#fff', fontWeight: '600' }}>{item.user?.displayName?.[0]?.toUpperCase() || 'U'}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 4 }}>
          <Text style={{ fontWeight: '600', color: '#111827', marginRight: 8 }}>{item.user?.displayName || 'Anonymous'}</Text>
          <Text style={{ fontSize: 12, color: '#9ca3af' }}>{item.created_at ? new Date(item.created_at).toLocaleDateString() : ''}</Text>
        </View>
        <Text style={{ color: '#374151' }}>{item.text}</Text>
      </View>
    </View>
  );

  const TAB_HEIGHT = 56; // matches BottomTabs minHeight
  const HEADER_HEIGHT = 56; // our local header approx height
  const keyboardVisible = keyboardHeight > 0;
  // Reduce lift by ~50% so the input stays closer to the bottom (corrected constant)
  const baseLift = (keyboardHeight - insets.bottom - TAB_HEIGHT -1114) / 2; // half the previous lift
  const liftBy = Math.max(0, baseLift);

  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: '#fff' }} behavior={Platform.OS === 'ios' ? 'padding' : 'height'} keyboardVerticalOffset={Platform.OS === 'ios' ? 48 : 48}>
      {/* Optional guest username prompt */}
      <Modal visible={showNamePrompt} transparent animationType="fade" onRequestClose={() => setShowNamePrompt(false)}>
        <View style={{ flex: 1, backgroundColor: 'rgba(0,0,0,0.35)', justifyContent: 'center', alignItems: 'center', padding: 24 }}>
          <View style={{ width: '100%', maxWidth: 420, backgroundColor: '#fff', borderRadius: 12, padding: 16 }}>
            <Text style={{ fontSize: 16, fontWeight: '700', color: '#0b0c10', marginBottom: 8 }}>Choose a display name</Text>
            <Text style={{ fontSize: 13, color: '#6b7280', marginBottom: 12 }}>Set a name to show with your comment. You can skip this and continue as guest.</Text>
            <TextInput
              value={nameInput}
              onChangeText={setNameInput}
              placeholder="e.g. Tino, Ama, GuestZim"
              placeholderTextColor="#9ca3af"
              style={{ borderWidth: 1, borderColor: '#e5e7eb', borderRadius: 8, paddingHorizontal: 12, paddingVertical: 10, color: '#111827', marginBottom: 12 }}
              autoFocus
              maxLength={120}
            />
            <View style={{ flexDirection: 'row', justifyContent: 'flex-end' }}>
              <TouchableOpacity onPress={async () => {
                // Skip: ensure headers set and proceed to submit
                await ensureGuestIdentity();
                setShowNamePrompt(false);
                setTimeout(() => handleSubmitComment(), 50);
              }} style={{ paddingVertical: 10, paddingHorizontal: 12, marginRight: 8 }}>
                <Text style={{ color: '#6b7280', fontWeight: '600' }}>Skip</Text>
              </TouchableOpacity>
              <TouchableOpacity onPress={async () => {
                const proposed = nameInput.trim();
                if (proposed.length > 0) {
                  await setGuestName(proposed);
                }
                setShowNamePrompt(false);
                setTimeout(() => handleSubmitComment(), 50);
              }} style={{ paddingVertical: 10, paddingHorizontal: 14, backgroundColor: '#3b82f6', borderRadius: 8 }}>
                <Text style={{ color: '#fff', fontWeight: '700' }}>Save & Post</Text>
              </TouchableOpacity>
            </View>
            <View style={{ marginTop: 10 }}>
              <Text style={{ fontSize: 12, color: '#6b7280' }}>For more features, log in when you get a chance.</Text>
            </View>
          </View>
        </View>
      </Modal>
      <View style={{ paddingTop: insets.top, paddingHorizontal: 16, paddingBottom: 12, borderBottomWidth: 1, borderBottomColor: '#f3f4f6', backgroundColor: '#fff', flexDirection: 'row', alignItems: 'center' }}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={{ padding: 8, marginRight: 8 }}>
          <Ionicons name="arrow-back" size={22} color="#0b0c10" />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={{ fontSize: 18, fontWeight: '700', color: '#0b0c10' }}>Comments</Text>
          {!!listingTitle && <Text style={{ fontSize: 12, color: '#6b7280' }} numberOfLines={1}>{listingTitle}</Text>}
        </View>
      </View>

      <FlatList
        ref={flatListRef}
        style={{ flex: 1 }}
        contentContainerStyle={{ padding: 16, paddingBottom: keyboardVisible ? Math.max(12, insets.bottom + 8) : insets.bottom + TAB_HEIGHT + 12 }}
        data={comments}
        keyExtractor={(it, idx) => `${it.id ?? 'c'}-${idx}`}
        renderItem={renderItem}
        onEndReached={() => hasMore && !loading && loadComments(nextCursor)}
        onEndReachedThreshold={0.5}
        keyboardShouldPersistTaps="handled"
        ListFooterComponent={loading ? <View style={{ paddingVertical: 16, alignItems: 'center' }}><ActivityIndicator size="small" color="#6b7280" /></View> : null}
      />

      <View style={{ paddingBottom: Math.max(insets.bottom, 6), paddingHorizontal: 12, paddingTop: 8, borderTopWidth: 1, borderTopColor: '#f3f4f6', backgroundColor: '#fff', marginBottom: Math.max(0, liftBy - 8) }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', backgroundColor: '#f9fafb', borderRadius: 20, paddingHorizontal: 12, paddingVertical: 6, borderWidth: 1, borderColor: '#e5e7eb' }}>
          <TextInput
            value={newComment}
            onChangeText={setNewComment}
            placeholder="Add a comment..."
            placeholderTextColor="#9ca3af"
            style={{ flex: 1, fontSize: 15, color: '#111827', maxHeight: 80, paddingVertical: 6 }}
            editable={!submitting}
            multiline
          />
          <TouchableOpacity onPress={handleSubmitComment} disabled={!newComment.trim() || submitting} style={{ width: 36, height: 36, borderRadius: 18, backgroundColor: !newComment.trim() || submitting ? '#d1d5db' : '#3b82f6', justifyContent: 'center', alignItems: 'center', marginLeft: 8 }}>
            {submitting ? <ActivityIndicator size="small" color="#ffffff" /> : <Ionicons name="send" size={16} color="#ffffff" />}
          </TouchableOpacity>
        </View>
      </View>
    </KeyboardAvoidingView>
  );
}


