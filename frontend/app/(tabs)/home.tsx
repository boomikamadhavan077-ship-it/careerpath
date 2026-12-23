import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Chip, Icon, Text, useTheme } from 'react-native-paper';
import {
  AppCard,
  EmptyState,
  ErrorState,
  LoadingView,
  ScreenContainer,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { useAuth } from '../../src/context/AuthContext';

export default function HomeScreen() {
  const theme = useTheme();
  const { profile, loading, profileError, refreshProfile } = useAuth();

  if (loading) {
    return <LoadingView message="Loading your dashboard..." />;
  }

  if (profileError) {
    return (
      <ScreenContainer>
        <ErrorState message={profileError} onRetry={() => void refreshProfile()} />
      </ScreenContainer>
    );
  }

  if (!profile) {
    return (
      <ScreenContainer>
        <EmptyState
          icon="account-alert-outline"
          title="Profile not ready"
          description="Refresh your profile to view your personalised placement roadmap."
          actionLabel="Refresh"
          onAction={() => void refreshProfile()}
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineSmall" style={styles.bold}>
          Hello, {profile.full_name || 'Student'}
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Target: {profile.preferences?.target_job_role ?? 'Not set'} •{' '}
          {profile.preferences?.daily_prep_minutes ?? 60} min/day
        </Text>
      </View>

      <AppCard>
        <Card.Content style={styles.goalCard}>
          <View style={styles.goalRow}>
            <Icon source="target" size={24} color={theme.colors.primary} />
            <View style={styles.flex}>
              <Text variant="titleMedium">Daily Placement Goal</Text>
              <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                {profile.preferences?.daily_prep_minutes ?? 60} minutes planned per day in{' '}
                {profile.preferences?.preferred_language ?? 'Python'} (
                {profile.preferences?.skill_level ?? 'Beginner'})
              </Text>
            </View>
          </View>
        </Card.Content>
      </AppCard>

      <Text variant="titleMedium" style={styles.sectionTitle}>
        Recommended Next Steps
      </Text>

      {profile.recommended_paths.length === 0 ? (
        <EmptyState
          title="No recommendations yet"
          description="Update your preferences in Profile to generate personalised recommendations."
        />
      ) : (
        profile.recommended_paths.map((item) => (
          <AppCard key={item.title}>
            <Card.Content style={styles.recContent}>
              <View style={styles.recHeader}>
                <Text variant="titleSmall" style={styles.flex}>
                  {item.title}
                </Text>
                <Chip compact>{item.priority}</Chip>
              </View>
              <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                {item.module} — {item.reason}
              </Text>
            </Card.Content>
          </AppCard>
        ))
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    gap: spacing.xs,
  },
  bold: {
    fontWeight: '700',
  },
  goalCard: {
    gap: spacing.sm,
  },
  goalRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  sectionTitle: {
    marginTop: spacing.xs,
    fontWeight: '600',
  },
  recContent: {
    gap: spacing.xs,
  },
  recHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  flex: {
    flex: 1,
  },
});
