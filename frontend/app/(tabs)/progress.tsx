import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, ProgressBar, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppCard,
  AppTextInput,
  EmptyState,
  ErrorState,
  LoadingView,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { progressService } from '../../src/services/modules.service';
import { DashboardSummary } from '../../src/types/modules';

export default function ProgressScreen() {
  const theme = useTheme();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [goalTitle, setGoalTitle] = useState('');
  const [goalMins, setGoalMins] = useState('45');

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setError(null);
    try {
      const summary = await progressService.getDashboard();
      setData(summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleAddGoal = async () => {
    if (goalTitle.trim().length < 2) {
      setError('Enter a goal title.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await progressService.createGoal({
        goal_title: goalTitle.trim(),
        target_minutes: Math.max(10, Number(goalMins) || 45),
      });
      setGoalTitle('');
      setSuccess('Daily goal added.');
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add daily goal.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Calculating real progress..." />;

  const maxWeekly = Math.max(1, ...(data?.weekly_minutes.map((w) => w.minutes) ?? [1]));

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineSmall" style={styles.bold}>
          Personal Progress
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          All counts, streaks, and weekly charts are calculated strictly from your real completed activity.
        </Text>
      </View>

      {error ? <ErrorState message={error} onRetry={() => void loadDashboard()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      {!data || data.total_activities === 0 ? (
        <EmptyState
          icon="chart-areaspline"
          title="No completed activity yet"
          description="Upload a resume, take an aptitude quiz, or complete a lesson in Learn/Practice to start tracking real progress."
          actionLabel="Refresh"
          onAction={() => void loadDashboard()}
        />
      ) : (
        <>
          <AppCard>
            <Card.Content style={styles.section}>
              <Text variant="titleMedium">
                Streak: {data.streak_days} day{data.streak_days === 1 ? '' : 's'} • Monthly Active:{' '}
                {data.monthly_active_minutes} min
              </Text>
              <Text variant="bodySmall">
                Resumes Analysed: {data.metrics.resume_analyses} • Interview Practice:{' '}
                {data.metrics.interview_attempts}
              </Text>
              <Text variant="bodySmall">
                Communication Days: {data.metrics.communication_days_practised}/30 • GD Attempts:{' '}
                {data.metrics.gd_attempts}
              </Text>
              <Text variant="bodySmall">
                Aptitude Tests: {data.metrics.aptitude_tests_taken} (Avg{' '}
                {data.metrics.aptitude_avg_percent}%) • Lessons: {data.metrics.lessons_completed}
              </Text>
              <Text variant="bodySmall">
                DSA Completed: {data.metrics.dsa_topics_completed}/13 • Coding Solved:{' '}
                {data.metrics.coding_problems_solved}
              </Text>
            </Card.Content>
          </AppCard>

          <AppCard>
            <Card.Content style={styles.section}>
              <Text variant="titleMedium">Last 7 Days Activity (Minutes)</Text>
              {data.weekly_minutes.map((w) => (
                <View key={w.date} style={styles.barRow}>
                  <Text variant="bodySmall" style={styles.dateLabel}>
                    {w.date.slice(5)}
                  </Text>
                  <View style={styles.flex}>
                    <ProgressBar progress={w.minutes / maxWeekly} />
                  </View>
                  <Text variant="bodySmall">{w.minutes}m</Text>
                </View>
              ))}
            </Card.Content>
          </AppCard>

          <AppCard>
            <Card.Content style={styles.section}>
              <Text variant="titleMedium">Recent Activity History</Text>
              {data.recent_activity.slice(0, 8).map((act) => (
                <Text key={act.id} variant="bodySmall">
                  • [{act.module}] {act.action}
                  {act.score !== null ? ` (${act.score}%)` : ''}
                </Text>
              ))}
            </Card.Content>
          </AppCard>
        </>
      )}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Set Today&apos;s Personal Goal</Text>
          {data?.today_goals.map((g) => (
            <Text key={g.id} variant="bodySmall" style={{ color: theme.colors.secondary }}>
              {g.is_completed ? '✓' : '○'} {g.goal_title} ({g.completed_minutes}/{g.target_minutes}m)
            </Text>
          ))}
          <AppTextInput label="Goal Title" value={goalTitle} onChangeText={setGoalTitle} />
          <AppTextInput
            label="Target Minutes"
            keyboardType="numeric"
            value={goalMins}
            onChangeText={setGoalMins}
          />
          <AppButton loading={busy} disabled={busy} onPress={handleAddGoal}>
            Add Daily Goal
          </AppButton>
        </Card.Content>
      </AppCard>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: { gap: spacing.xs },
  bold: { fontWeight: '700' },
  section: { gap: spacing.sm },
  barRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  dateLabel: { width: 44 },
  flex: { flex: 1 },
});
