import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { Card, Chip, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppCard,
  AppTextInput,
  CodeBlock,
  ErrorState,
  LoadingView,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { dsaService } from '../../src/services/modules.service';
import { DSATopicItem } from '../../src/types/modules';

type VizMode = 'sort' | 'search' | 'stack' | 'queue' | 'tree' | 'dp';

const VIZ_MODES: { value: VizMode; label: string }[] = [
  { value: 'sort', label: 'Bubble Sort' },
  { value: 'search', label: 'Binary Search' },
  { value: 'stack', label: 'Stack' },
  { value: 'queue', label: 'Queue' },
  { value: 'tree', label: 'Tree BFS' },
  { value: 'dp', label: 'DP Table' },
];

interface VisualStep {
  items: number[];
  activeIndices: number[];
  description: string;
}

function generateVisualSteps(mode: VizMode): VisualStep[] {
  if (mode === 'sort') {
    const arr = [5, 1, 4, 2];
    const steps: VisualStep[] = [{ items: [...arr], activeIndices: [], description: 'Initial array [5, 1, 4, 2]' }];
    for (let i = 0; i < arr.length; i++) {
      for (let j = 0; j < arr.length - i - 1; j++) {
        steps.push({ items: [...arr], activeIndices: [j, j + 1], description: `Compare ${arr[j]} and ${arr[j + 1]}` });
        if (arr[j] > arr[j + 1]) {
          [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
          steps.push({ items: [...arr], activeIndices: [j, j + 1], description: `Swapped -> [${arr.join(', ')}]` });
        }
      }
    }
    steps.push({ items: [...arr], activeIndices: [], description: 'Array sorted in ascending order!' });
    return steps;
  }
  if (mode === 'search') {
    const arr = [2, 5, 8, 12, 16, 23];
    return [
      { items: arr, activeIndices: [2], description: 'Binary Search target=16: mid=2 (val 8 < 16), move left=3' },
      { items: arr, activeIndices: [4], description: 'Check mid=4 (val 16 == 16): Target found at index 4!' },
    ];
  }
  if (mode === 'stack') {
    return [
      { items: [10], activeIndices: [0], description: 'push(10) -> top at 10' },
      { items: [10, 20], activeIndices: [1], description: 'push(20) -> top at 20' },
      { items: [10, 20, 30], activeIndices: [2], description: 'push(30) -> top at 30' },
      { items: [10, 20], activeIndices: [1], description: 'pop() removes 30 -> top returns to 20' },
    ];
  }
  if (mode === 'tree') {
    const heapTree = [10, 6, 15, 3, 8, 12, 20];
    return [
      { items: heapTree, activeIndices: [0], description: 'BFS Level 0: visit root 10, enqueue children (6, 15)' },
      { items: heapTree, activeIndices: [1, 2], description: 'BFS Level 1: visit 6 and 15, enqueue leaves' },
      { items: heapTree, activeIndices: [3, 4, 5, 6], description: 'BFS Level 2: visit leaf nodes 3, 8, 12, 20 -> O(V + E)' },
    ];
  }
  if (mode === 'dp') {
    return [
      { items: [0, 1, 0, 0, 0], activeIndices: [0, 1], description: 'Base cases: dp[0]=0, dp[1]=1' },
      { items: [0, 1, 1, 0, 0], activeIndices: [2], description: 'dp[2] = dp[1] + dp[0] = 1' },
      { items: [0, 1, 1, 2, 0], activeIndices: [3], description: 'dp[3] = dp[2] + dp[1] = 2' },
      { items: [0, 1, 1, 2, 3], activeIndices: [4], description: 'dp[4] = dp[3] + dp[2] = 3 (O(n) time, no repeated recursion)' },
    ];
  }
  return [
    { items: [10], activeIndices: [0], description: 'enqueue(10) -> front=10' },
    { items: [10, 20], activeIndices: [0, 1], description: 'enqueue(20) -> rear=20' },
    { items: [20], activeIndices: [0], description: 'dequeue() removes front 10 -> new front=20' },
  ];
}

export default function DSAScreen() {
  const theme = useTheme();
  const [topics, setTopics] = useState<DSATopicItem[]>([]);
  const [selected, setSelected] = useState<DSATopicItem | null>(null);
  const [notes, setNotes] = useState('');

  const [vizMode, setVizMode] = useState<VizMode>('sort');
  const [stepIdx, setStepIdx] = useState(0);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const steps = useMemo(() => generateVisualSteps(vizMode), [vizMode]);
  const currentStep = steps[Math.min(stepIdx, steps.length - 1)];

  const loadTopics = useCallback(async () => {
    setError(null);
    try {
      const list = await dsaService.listTopics();
      setTopics(list);
      if (list.length > 0) {
        setSelected((prev) => {
          if (prev) {
            const refreshed = list.find((item) => item.id === prev.id);
            return refreshed ?? prev;
          }
          setNotes(list[0].notes);
          return list[0];
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load DSA topics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTopics();
  }, [loadTopics]);

  const handleSaveStatus = async (status: 'not_started' | 'in_progress' | 'completed') => {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await dsaService.updateProgress(selected.id, status, notes);
      setSuccess(`Updated ${selected.title} status to "${status}".`);
      await loadTopics();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update DSA progress.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading DSA Visualiser..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadTopics()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Interactive 2D Step-by-Step Visualiser</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
            {VIZ_MODES.map((m) => (
              <Chip
                key={m.value}
                selected={vizMode === m.value}
                onPress={() => {
                  setVizMode(m.value);
                  setStepIdx(0);
                }}
              >
                {m.label}
              </Chip>
            ))}
          </ScrollView>
          <View style={styles.vizRow}>
            {currentStep.items.map((val, idx) => {
              const active = currentStep.activeIndices.includes(idx);
              return (
                <View
                  key={`${idx}-${val}`}
                  accessible
                  accessibilityLabel={`Element ${val} at index ${idx}${active ? ', active' : ''}`}
                  style={[
                    styles.vizBox,
                    {
                      backgroundColor: active ? theme.colors.primary : theme.colors.surfaceVariant,
                      borderColor: theme.colors.outline,
                    },
                  ]}
                >
                  <Text
                    variant="titleMedium"
                    style={{ color: active ? theme.colors.onPrimary : theme.colors.onSurface }}
                  >
                    {val}
                  </Text>
                </View>
              );
            })}
          </View>
          <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
            Step {stepIdx + 1}/{steps.length}: {currentStep.description}
          </Text>
          <View style={styles.rowBetween}>
            <AppButton mode="outlined" onPress={() => setStepIdx(0)}>
              Reset
            </AppButton>
            <AppButton onPress={() => setStepIdx((p) => (p + 1 < steps.length ? p + 1 : 0))}>
              {stepIdx + 1 < steps.length ? 'Next Step' : 'Restart'}
            </AppButton>
          </View>
        </Card.Content>
      </AppCard>

      <View style={styles.chips}>
        {topics.map((t) => (
          <Chip
            key={t.id}
            selected={selected?.id === t.id}
            onPress={() => {
              setSelected(t);
              setNotes(t.notes);
            }}
          >
            {t.title} ({t.status === 'completed' ? '✓' : t.status})
          </Chip>
        ))}
      </View>

      {selected ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">
              {selected.title} ({selected.category})
            </Text>
            <Text variant="bodySmall">{selected.concept_explanation}</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
              Time: {selected.time_complexity} | Space: {selected.space_complexity}
            </Text>
            <Text variant="titleSmall">Pseudocode</Text>
            <CodeBlock>{selected.pseudocode}</CodeBlock>
            {selected.code_examples.python ? (
              <>
                <Text variant="titleSmall">Python Example</Text>
                <CodeBlock>{selected.code_examples.python}</CodeBlock>
              </>
            ) : null}
            <Text variant="titleSmall">Practice Questions</Text>
            {selected.practice_questions.map((q, i) => (
              <Text key={i} variant="bodySmall">
                • {q}
              </Text>
            ))}
            <AppTextInput label="Personal Revision Notes" multiline value={notes} onChangeText={setNotes} />
            <View style={styles.rowBetween}>
              <AppButton mode="outlined" onPress={() => void handleSaveStatus('in_progress')} disabled={busy}>
                In Progress
              </AppButton>
              <AppButton onPress={() => void handleSaveStatus('completed')} disabled={busy}>
                Mark Completed
              </AppButton>
            </View>
          </Card.Content>
        </AppCard>
      ) : null}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  vizRow: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', gap: spacing.xs, paddingVertical: spacing.md },
  vizBox: { minWidth: 44, height: 44, paddingHorizontal: 8, borderRadius: 10, borderWidth: 1, justifyContent: 'center', alignItems: 'center' },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
