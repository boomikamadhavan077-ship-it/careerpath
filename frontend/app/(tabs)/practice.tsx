import React from 'react';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Card, Icon, Text, useTheme } from 'react-native-paper';
import { AppButton, AppCard, ScreenContainer } from '../../src/components/common';
import { spacing } from '../../src/constants/theme';

const PRACTICE_MODULES = [
  {
    title: 'AI Resume Analyser',
    icon: 'file-document-outline',
    route: '/modules/resume' as const,
    summary: 'Upload PDF/DOCX resumes, match against JDs, inspect missing skills, edit & download DOCX.',
  },
  {
    title: 'LinkedIn Profile Improvement',
    icon: 'account-tie-outline',
    route: '/modules/linkedin' as const,
    summary: 'Completeness audit, Headline/About/Post generators, and posting planner.',
  },
  {
    title: 'Interview Preparation',
    icon: 'comment-question-outline',
    route: '/modules/interview' as const,
    summary: 'HR, Technical, Project-based, Behavioural & STAR method answer feedback.',
  },
  {
    title: '30-Day Communication Challenge',
    icon: 'microphone-outline',
    route: '/modules/communication' as const,
    summary: 'Daily prompts, private recording, transcript, WPM, filler & grammar feedback.',
  },
  {
    title: 'Group Discussion Practice',
    icon: 'account-group-outline',
    route: '/modules/gd' as const,
    summary: '9 GD categories, For/Against points, countdown timer, and self-evaluation.',
  },
];

export default function PracticeScreen() {
  const theme = useTheme();

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineSmall" style={styles.bold}>
          Practice
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Hands-on placement preparation tools connected to your private account.
        </Text>
      </View>

      {PRACTICE_MODULES.map((mod) => (
        <AppCard key={mod.title} onPress={() => router.push(mod.route)}>
          <Card.Content style={styles.cardRow}>
            <Icon source={mod.icon} size={28} color={theme.colors.secondary} />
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
                Start Practice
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
