import React from 'react';
import { StyleSheet, View } from 'react-native';
import { ActivityIndicator, Button, Card, Icon, Text, useTheme } from 'react-native-paper';
import { radius, spacing } from '../../constants/theme';

export function LoadingView({ message = 'Loading...' }: { message?: string }) {
  const theme = useTheme();
  return (
    <View style={styles.center}>
      <ActivityIndicator size="large" color={theme.colors.primary} />
      <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant, marginTop: spacing.sm }}>
        {message}
      </Text>
    </View>
  );
}

export function EmptyState({
  icon = 'inbox-outline',
  title,
  description,
  actionLabel,
  onAction,
}: {
  icon?: string;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  const theme = useTheme();
  return (
    <Card style={[styles.card, { backgroundColor: theme.colors.surface }]} mode="outlined">
      <Card.Content style={styles.centerContent}>
        <Icon source={icon} size={40} color={theme.colors.onSurfaceVariant} />
        <Text variant="titleMedium" style={styles.title}>
          {title}
        </Text>
        <Text variant="bodyMedium" style={[styles.desc, { color: theme.colors.onSurfaceVariant }]}>
          {description}
        </Text>
        {actionLabel && onAction ? (
          <Button mode="contained" onPress={onAction} style={{ marginTop: spacing.md }}>
            {actionLabel}
          </Button>
        ) : null}
      </Card.Content>
    </Card>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  const theme = useTheme();
  return (
    <Card
      style={[
        styles.card,
        { backgroundColor: theme.colors.errorContainer, borderColor: theme.colors.error },
      ]}
      mode="outlined"
    >
      <Card.Content style={styles.bannerContent}>
        <Icon source="alert-circle-outline" size={24} color={theme.colors.error} />
        <View style={styles.flex}>
          <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
            {message}
          </Text>
          {onRetry ? (
            <Button mode="text" compact onPress={onRetry} textColor={theme.colors.error} style={{ alignSelf: 'flex-start', marginLeft: -8 }}>
              Try Again
            </Button>
          ) : null}
        </View>
      </Card.Content>
    </Card>
  );
}

export function SuccessBanner({ message }: { message: string }) {
  const theme = useTheme();
  return (
    <Card
      style={[
        styles.card,
        {
          backgroundColor: theme.colors.secondaryContainer,
          borderColor: theme.colors.secondary,
        },
      ]}
      mode="outlined"
    >
      <Card.Content style={styles.bannerContent}>
        <Icon source="check-circle-outline" size={22} color={theme.colors.secondary} />
        <Text variant="bodyMedium" style={[styles.flex, { color: theme.colors.onSecondaryContainer }]}>
          {message}
        </Text>
      </Card.Content>
    </Card>
  );
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: spacing.xl,
  },
  card: {
    borderRadius: radius.md,
  },
  centerContent: {
    alignItems: 'center',
    paddingVertical: spacing.lg,
  },
  title: {
    marginTop: spacing.sm,
    textAlign: 'center',
  },
  desc: {
    marginTop: spacing.xs,
    textAlign: 'center',
  },
  bannerContent: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  flex: {
    flex: 1,
  },
});
