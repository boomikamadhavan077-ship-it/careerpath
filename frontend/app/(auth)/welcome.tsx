import React from 'react';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Card, Icon, Text, useTheme } from 'react-native-paper';
import { AppButton, AppCard, ScreenContainer } from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { isSupabaseConfigured } from '../../src/services/supabase';

const HIGHLIGHTS = [
  { icon: 'file-document-check-outline', text: 'ATS-friendly Resume & JD matching' },
  { icon: 'microphone-outline', text: '30-Day Communication & GD practice' },
  { icon: 'code-braces', text: 'Aptitude, Role Paths & 2D DSA visualiser' },
];

export default function WelcomeScreen() {
  const theme = useTheme();

  return (
    <ScreenContainer>
      <View style={styles.hero}>
        <View style={[styles.badge, { backgroundColor: theme.colors.primaryContainer }]}>
          <Icon source="school-outline" size={36} color={theme.colors.primary} />
        </View>
        <Text variant="headlineLarge" style={styles.title}>
          CareerPath
        </Text>
        <Text variant="bodyLarge" style={[styles.subtitle, { color: theme.colors.onSurfaceVariant }]}>
          An affordable, structured placement preparation workspace for students and fresh graduates.
        </Text>
      </View>

      {!isSupabaseConfigured ? (
        <Card style={{ backgroundColor: theme.colors.errorContainer }} mode="outlined">
          <Card.Content>
            <Text variant="bodySmall" style={{ color: theme.colors.error }}>
              Supabase credentials are not configured yet in frontend/.env. Add EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY to enable live sign-in.
            </Text>
          </Card.Content>
        </Card>
      ) : null}

      <AppCard>
        <Card.Content style={styles.list}>
          {HIGHLIGHTS.map((item) => (
            <View key={item.text} style={styles.row}>
              <Icon source={item.icon} size={22} color={theme.colors.secondary} />
              <Text variant="bodyMedium" style={styles.flex}>
                {item.text}
              </Text>
            </View>
          ))}
        </Card.Content>
      </AppCard>

      <View style={styles.actions}>
        <AppButton onPress={() => router.push('/(auth)/register')}>Create Free Account</AppButton>
        <AppButton mode="outlined" onPress={() => router.push('/(auth)/login')}>
          Sign In
        </AppButton>
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  hero: {
    alignItems: 'center',
    marginTop: spacing.lg,
    gap: spacing.sm,
  },
  badge: {
    width: 72,
    height: 72,
    borderRadius: 18,
    justifyContent: 'center',
    alignItems: 'center',
  },
  title: {
    fontWeight: '700',
  },
  subtitle: {
    textAlign: 'center',
    paddingHorizontal: spacing.sm,
  },
  list: {
    gap: spacing.md,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  flex: {
    flex: 1,
  },
  actions: {
    gap: spacing.sm,
    marginTop: spacing.sm,
  },
});
