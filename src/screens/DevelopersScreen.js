import React from 'react';
import { View, Text, ScrollView, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useTheme } from '../contexts/ThemeContext';

export default function DevelopersScreen({ navigation }) {
  const { colors } = useTheme();

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <View style={[styles.header, { borderBottomColor: colors.borderLight, backgroundColor: colors.surface }]}>
        <TouchableOpacity onPress={navigation?.goBack} style={styles.backBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.text} />
        </TouchableOpacity>
        <Text style={[styles.headerTitle, { color: colors.text }]}>Developers</Text>
        <View style={styles.headerRight} />
      </View>

      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.borderLight }]}>
          <Text style={[styles.name, { color: colors.text }]}>NOTICEBOARD ZIMBABWE SEPTEMBER 2025</Text>
          <Text style={[styles.role, { color: colors.textSecondary }]}>Principal Engineer — Noticeboard Zimbabwe</Text>
          <Text style={[styles.paragraph, { color: colors.textSecondary }]}>Ezekiel Isael Rego is the principal engineer for Noticeboard Zimbabwe (Version 2). Version 1 is credited to Contessa Soft (Pvt) Ltd.</Text>
          <Text style={[styles.paragraph, { color: colors.textSecondary }]}>Responsibilities: platform architecture, backend APIs, mobile application, deployment, observability, data integrity, and security controls.</Text>
          <Text style={[styles.paragraph, { color: colors.textSecondary }]}>Core focus areas: performance, reliability, predictable data flows, clear service contracts, and maintainability.</Text>
          <Text style={[styles.paragraph, { color: colors.textSecondary }]}>Scope includes: feature planning, release management, incident response, and continuous improvement of developer workflows.</Text>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    height: 56,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    borderBottomWidth: 1,
  },
  backBtn: {
    width: 40,
    height: 40,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 20,
  },
  headerTitle: {
    flex: 1,
    textAlign: 'center',
    fontSize: 18,
    fontWeight: '700',
  },
  headerRight: {
    width: 40,
  },
  content: {
    padding: 20,
  },
  card: {
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
  },
  name: {
    fontSize: 22,
    fontWeight: '800',
    marginBottom: 4,
  },
  role: {
    fontSize: 14,
    marginBottom: 12,
  },
  paragraph: {
    fontSize: 15,
    lineHeight: 22,
    marginBottom: 12,
  },
});


