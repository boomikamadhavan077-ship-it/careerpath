import React, { useCallback, useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Checkbox, Chip, SegmentedButtons, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppCard,
  AppTextInput,
  ErrorState,
  LoadingView,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { gdService } from '../../src/services/modules.service';
import { GDTopicItem } from '../../src/types/modules';

const CHECKLIST_ITEMS = [
  { key: 'clear_opening', label: 'Started with a clear, structured opening statement' },
  { key: 'balanced_points', label: 'Covered supporting facts or real-world examples' },
  { key: 'handled_counter', label: 'Addressed a potential counterargument respectfully' },
  { key: 'clear_conclusion', label: 'Wrapped up with a concise, actionable conclusion' },
];

export default function GDScreen() {
  const theme = useTheme();
  const [topics, setTopics] = useState<GDTopicItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [stance, setStance] = useState<'For' | 'Against' | 'Balanced'>('For');
  const [notes, setNotes] = useState('');
  const [checklist, setChecklist] = useState<Record<string, boolean>>({});

  const [secondsLeft, setSecondsLeft] = useState(120);
  const [running, setRunning] = useState(false);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const list = await gdService.listTopics();
      setTopics(list);
      if (list.length > 0) {
        setSelectedId((prev) => prev ?? list[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load GD topics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [loadData]);

  const toggleTimer = () => {
    if (running) {
      if (timerRef.current) clearInterval(timerRef.current);
      setRunning(false);
      return;
    }
    setRunning(true);
    timerRef.current = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          if (timerRef.current) clearInterval(timerRef.current);
          setRunning(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const handleSavePractice = async () => {
    if (!selectedId) return;
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await gdService.submitAttempt({
        topic_id: selectedId,
        stance,
        duration_seconds: Math.max(15, 120 - secondsLeft),
        self_eval_checklist: checklist,
        notes,
      });
      setSuccess('GD practice attempt recorded in your progress.');
      setNotes('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save GD practice.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading GD Topics..." />;

  const active = topics.find((t) => t.id === selectedId);

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <View style={styles.chips}>
        {topics.map((t) => (
          <Chip key={t.id} selected={t.id === selectedId} onPress={() => setSelectedId(t.id)}>
            {t.category} ({t.difficulty})
          </Chip>
        ))}
      </View>

      {active ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">{active.title}</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              {active.explanation}
            </Text>

            <Text variant="titleSmall">For Arguments</Text>
            {active.for_points.map((p, i) => (
              <Text key={i} variant="bodySmall">
                • {p}
              </Text>
            ))}

            <Text variant="titleSmall">Against Arguments</Text>
            {active.against_points.map((p, i) => (
              <Text key={i} variant="bodySmall">
                • {p}
              </Text>
            ))}

            <Text variant="titleSmall">Counterarguments & Examples</Text>
            {active.counterarguments.map((p, i) => (
              <Text key={i} variant="bodySmall">
                • {p}
              </Text>
            ))}

            <Text variant="titleSmall">Opening & Conclusion Samples</Text>
            {active.opening_examples.map((p, i) => (
              <Text key={`o-${i}`} variant="bodySmall" style={{ color: theme.colors.secondary }}>
                Opening: {p}
              </Text>
            ))}
            {active.conclusion_examples.map((p, i) => (
              <Text key={`c-${i}`} variant="bodySmall" style={{ color: theme.colors.primary }}>
                Conclusion: {p}
              </Text>
            ))}
          </Card.Content>
        </AppCard>
      ) : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Timed Solo Practice ({secondsLeft}s remaining)</Text>
          <View style={styles.rowBetween}>
            <AppButton mode="outlined" onPress={toggleTimer}>
              {running ? 'Pause Timer' : 'Start 2-Min Timer'}
            </AppButton>
            <AppButton
              mode="text"
              onPress={() => {
                if (timerRef.current) clearInterval(timerRef.current);
                setRunning(false);
                setSecondsLeft(120);
              }}
            >
              Reset
            </AppButton>
          </View>

          <SegmentedButtons
            value={stance}
            onValueChange={(v) => setStance(v as 'For' | 'Against' | 'Balanced')}
            buttons={[
              { value: 'For', label: 'For' },
              { value: 'Against', label: 'Against' },
              { value: 'Balanced', label: 'Balanced' },
            ]}
          />

          <Text variant="titleSmall">Self-Evaluation Checklist</Text>
          {CHECKLIST_ITEMS.map((item) => (
            <Checkbox.Item
              key={item.key}
              label={item.label}
              status={checklist[item.key] ? 'checked' : 'unchecked'}
              onPress={() => setChecklist((p) => ({ ...p, [item.key]: !p[item.key] }))}
            />
          ))}

          <AppTextInput label="Key Notes / Takeaways" multiline value={notes} onChangeText={setNotes} />
          <AppButton loading={busy} disabled={busy} onPress={handleSavePractice}>
            Save GD Practice
          </AppButton>
        </Card.Content>
      </AppCard>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
