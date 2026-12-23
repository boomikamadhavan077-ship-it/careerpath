import React from 'react';
import { Redirect } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { ActivityIndicator, Icon, Text, useTheme } from 'react-native-paper';
import { ErrorState, ScreenContainer } from '../src/components/common';
import { useAuth } from '../src/context/AuthContext';
import { spacing } from '../src/constants/theme';

export default function SplashGateScreen() {
  const theme = useTheme();
  const { session, profile, loading, profileError, refreshProfile } = useAuth();

  if (loading) {
    return (
      <ScreenContainer scrollable={false}>
        <View style={styles.splash}>
          <View style={[styles.logoBox, { backgroundColor: theme.colors.primaryContainer }]}>
            <Icon source="briefcase-check-outline" size={44} color={theme.colors.primary} />
          </View>
          <Text variant="headlineMedium" style={styles.brand}>
            CareerPath
          </Text>
          <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
            AI-Powered Placement Preparation
          </Text>
          <ActivityIndicator size="small" color={theme.colors.primary} style={{ marginTop: spacing.lg }} />
        </View>
      </ScreenContainer>
    );
  }

  if (!session) {
    return <Redirect href="/(auth)/welcome" />;
  }

  if (profileError) {
    return (
      <ScreenContainer>
        <View style={styles.errorWrap}>
          <ErrorState message={profileError} onRetry={() => void refreshProfile()} />
        </View>
      </ScreenContainer>
    );
  }

  if (!profile || !profile.onboarding_completed) {
    return <Redirect href="/(auth)/onboarding" />;
  }

  return <Redirect href="/(tabs)/home" />;
}

const styles = StyleSheet.create({
  splash: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    gap: spacing.xs,
  },
  logoBox: {
    width: 80,
    height: 80,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: spacing.sm,
  },
  brand: {
    fontWeight: '700',
  },
  errorWrap: {
    marginTop: spacing.xl,
  },
});
