import React from 'react';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Card, Icon, Text, useTheme } from 'react-native-paper';
import { AppButton, AppCard, ScreenContainer } from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { useAuth } from '../../src/context/AuthContext';

const LEARNING_MODULES = [
  {
    title: 'Aptitude Preparation',
    icon: 'calculator-variant-outline',
    route: '/modules/aptitude' as const,
    summary: 'Quantitative, Logical Reasoning, Verbal Ability, Data Interpretation, formulas & company tests.',
  },
  {
    title: 'Programming & Coding Sandbox',
    icon: 'code-tags',
    route: '/modules/programming' as const,
    summary: 'Role-based paths across Python, C, C++, Java, JavaScript, SQL + isolated Judge0 sandbox.',
  },
  {
    title: 'DSA 2D Visual Learning',
    icon: 'graph-outline',
    route: '/modules/dsa' as const,
    summary: 'Interactive 2D step-by-step visualisations, pseudocode, complexity, and 13 core topics.',
  },
];

export default function LearnScreen() {
  const theme = useTheme();
  const { profile } = useAuth();

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineSmall" style={styles.bold}>
          Learn
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Tailored for {profile?.preferences?.preferred_language ?? 'your preferred language'} •{' '}
          {profile?.preferences?.target_job_role ?? 'your target role'}.
        </Text>
      </View>

      {LEARNING_MODULES.map((mod) => (
        <AppCard key={mod.title} onPress={() => router.push(mod.route)}>
          <Card.Content style={styles.cardRow}>
            <Icon source={mod.icon} size={28} color={theme.colors.primary} />
            <View style={styles.flex}>
              <Text variant="titleMedium">{mod.title}</Text>
              <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                {mod.summary}
              </Text>
              <AppButton
                mode="text"
                compact
                style={styles.openBtn}
                onPress={() => router.push(mod.route)}
              >
                Open Module
              </AppButton>
            </View>
          </Card.Content>
        </AppCard>
      ))}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: { gap: spacing.xs },
  bold: { fontWeight: '700' },
  cardRow: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.md },
  flex: { flex: 1, gap: spacing.xs },
  openBtn: { alignSelf: 'flex-start', marginLeft: -8 },
});
