import React from 'react';
import { StyleSheet } from 'react-native';
import { Card, Text, useTheme } from 'react-native-paper';
import { AppCard, ScreenContainer } from '../../src/components/common';
import { spacing } from '../../src/constants/theme';

export default function PrivacyPolicyScreen() {
  const theme = useTheme();

  return (
    <ScreenContainer>
      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleLarge">CareerPath Privacy & Data Controls</Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            Effective Date: December 2026
          </Text>
          <Text variant="bodyMedium">
            1. Private File Storage: Uploaded resumes, audio recordings, and video recordings are stored in private Supabase Storage buckets scoped strictly to your user ID and accessed only through short-lived signed URLs.
          </Text>
          <Text variant="bodyMedium">
            2. Database Isolation: All personal records (profiles, analyses, interview attempts, aptitude tests, progress) are protected by Supabase Row Level Security (RLS) and FastAPI JWT verification.
          </Text>
          <Text variant="bodyMedium">
            3. Optional External AI Consent: External AI suggestions are disabled unless you explicitly enable AI Processing Consent in Onboarding or Profile. Core local/rule-based features work without external AI.
          </Text>
          <Text variant="bodyMedium">
            4. Automated Estimates Disclaimer: Resume compatibility scores and speech metrics (WPM, fillers, pauses, grammar) are automated estimates—never actual company ATS outcomes or pronunciation/emotion measurements.
          </Text>
          <Text variant="bodyMedium">
            5. Retention & Deletion: You can permanently delete individual resumes, individual speaking recordings (default retention 90 days), or your entire account (including all stored files and database records) from Profile at any time.
          </Text>
        </Card.Content>
      </AppCard>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.md },
});
