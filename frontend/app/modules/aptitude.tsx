import React, { useCallback, useEffect, useState } from 'react';
import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { Linking, StyleSheet, View } from 'react-native';
import { Card, Chip, RadioButton, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppCard,
  ErrorState,
  LoadingView,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { API_BASE_URL, getAuthToken } from '../../src/services/apiClient';
import { aptitudeService } from '../../src/services/modules.service';
import {
  AptitudeCategory,
  AptitudeQuestion,
  AptitudeSubmitResult,
  AptitudeTopic,
} from '../../src/types/modules';

interface AptitudeHistoryItem {
  id: string;
  topic_id: string | null;
  company_tag: string | null;
  score: number;
  total_questions: number;
  time_taken_seconds: number;
  created_at: string;
}

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

const COMPANIES = ['All', 'Zoho', 'TCS', 'Accenture', 'Cognizant', 'Infosys', 'Hexaware'];

export default function AptitudeScreen() {
  const theme = useTheme();
  const [categories, setCategories] = useState<AptitudeCategory[]>([]);
  const [topics, setTopics] = useState<AptitudeTopic[]>([]);
  const [questions, setQuestions] = useState<AptitudeQuestion[]>([]);
  const [history, setHistory] = useState<AptitudeHistoryItem[]>([]);

  const [selectedCat, setSelectedCat] = useState<string | null>(null);
  const [selectedTopic, setSelectedTopic] = useState<AptitudeTopic | null>(null);
  const [selectedCompany, setSelectedCompany] = useState('All');
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [result, setResult] = useState<AptitudeSubmitResult | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadBase = useCallback(async () => {
    setError(null);
    try {
      const [cats, topList, hist] = await Promise.all([
        aptitudeService.listCategories(),
        aptitudeService.listTopics(selectedCat ?? undefined),
        aptitudeService.listHistory(),
      ]);
      setCategories(cats);
      setTopics(topList);
      setHistory(hist);
      if (topList.length > 0) {
        setSelectedTopic(topList[0]);
      }
      const qs = await aptitudeService.listQuestions(
        topList[0]?.id,
        selectedCompany === 'All' ? undefined : selectedCompany,
      );
      setQuestions(qs);
      setElapsedSeconds(0);
      setResult(null);
      setAnswers({});
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load aptitude module.');
    } finally {
      setLoading(false);
    }
  }, [selectedCat, selectedCompany]);

  useEffect(() => {
    void loadBase();
  }, [loadBase]);

  useEffect(() => {
    if (questions.length === 0 || result !== null) return;
    const timer = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [questions.length, result]);

  const handleSelectTopic = async (topic: AptitudeTopic) => {
    setSelectedTopic(topic);
    setResult(null);
    setAnswers({});
    setElapsedSeconds(0);
    setError(null);
    try {
      const qs = await aptitudeService.listQuestions(
        topic.id,
        selectedCompany === 'All' ? undefined : selectedCompany,
      );
      setQuestions(qs);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load topic questions.');
    }
  };

  const handleDownloadFormulaSheet = async () => {
    if (!selectedTopic) return;
    setBusy(true);
    try {
      const token = await getAuthToken();
      const targetFile = new File(Paths.document, `${selectedTopic.slug}_formulas.txt`);
      const dl = await File.downloadFileAsync(
        `${API_BASE_URL}/api/v1/aptitude/topics/${selectedTopic.id}/formula-sheet`,
        targetFile,
        { headers: { Authorization: `Bearer ${token}` }, idempotent: true },
      );
      if (await Sharing.isAvailableAsync()) {
        await Sharing.shareAsync(dl.uri);
      } else {
        setSuccess(`Formula sheet saved to ${dl.uri}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to download formula sheet.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitTest = async () => {
    const answerList = Object.entries(answers).map(([question_id, selected_option_index]) => ({
      question_id,
      selected_option_index,
    }));
    if (answerList.length === 0) {
      setError('Select at least one answer before submitting.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await aptitudeService.submitTest({
        topic_id: selectedTopic?.id,
        company_tag: selectedCompany === 'All' ? undefined : selectedCompany,
        time_taken_seconds: Math.max(1, elapsedSeconds),
        answers: answerList,
      });
      setResult(res);
      const updatedHist = await aptitudeService.listHistory();
      setHistory(updatedHist);
      setSuccess(`Submitted in ${formatDuration(elapsedSeconds)}! Score: ${res.score}/${res.total_questions} (${res.percentage}%)`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Test submission failed.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading Aptitude Prep..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadBase()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <View style={styles.chips}>
        <Chip selected={!selectedCat} onPress={() => setSelectedCat(null)}>
          All Categories
        </Chip>
        {categories.map((c) => (
          <Chip key={c.id} selected={selectedCat === c.id} onPress={() => setSelectedCat(c.id)}>
            {c.name}
          </Chip>
        ))}
      </View>

      <View style={styles.chips}>
        {topics.map((t) => (
          <Chip key={t.id} selected={selectedTopic?.id === t.id} onPress={() => void handleSelectTopic(t)}>
            {t.title}
          </Chip>
        ))}
      </View>

      {selectedTopic ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">{selectedTopic.title}</Text>
            <Text variant="bodySmall">{selectedTopic.concept_explanation}</Text>
            <Text variant="titleSmall">Important Formulas</Text>
            {selectedTopic.important_formulas.map((f, i) => (
              <Text key={i} variant="bodySmall">
                • {f}
              </Text>
            ))}
            <Text variant="titleSmall">Cheat Sheet</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
              {selectedTopic.cheat_sheet_summary}
            </Text>
            {selectedTopic.solved_examples.length > 0 ? (
              <>
                <Text variant="titleSmall">Solved Examples</Text>
                {selectedTopic.solved_examples.map((ex, i) => (
                  <View key={i} style={styles.exampleBox}>
                    <Text variant="labelLarge">Q: {ex.question}</Text>
                    <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                      Solution: {ex.solution}
                    </Text>
                  </View>
                ))}
              </>
            ) : null}
            <AppButton mode="outlined" onPress={handleDownloadFormulaSheet} disabled={busy}>
              Download Formula Sheet
            </AppButton>
            {selectedTopic.tutorial_links.map((link) => (
              <AppButton key={link.url} mode="text" onPress={() => void Linking.openURL(link.url)}>
                Free Tutorial: {link.title}
              </AppButton>
            ))}
          </Card.Content>
        </AppCard>
      ) : null}

      <View style={styles.rowBetween}>
        <Text variant="titleSmall">Company Pattern Filter (Indicative Only)</Text>
        <Chip compact icon="timer-outline">
          {formatDuration(elapsedSeconds)}
        </Chip>
      </View>
      <View style={styles.chips}>
        {COMPANIES.map((comp) => (
          <Chip key={comp} selected={selectedCompany === comp} onPress={() => setSelectedCompany(comp)}>
            {comp}
          </Chip>
        ))}
      </View>

      {questions.map((q, idx) => (
        <AppCard key={q.id}>
          <Card.Content style={styles.section}>
            <Text variant="titleSmall">
              Q{idx + 1} ({q.difficulty}
              {q.company_tag ? ` • ${q.company_tag} Indicative` : ''}): {q.question_text}
            </Text>
            <RadioButton.Group
              onValueChange={(val) => setAnswers((p) => ({ ...p, [q.id]: Number(val) }))}
              value={answers[q.id] !== undefined ? String(answers[q.id]) : ''}
            >
              {q.options.map((opt, optIdx) => (
                <RadioButton.Item key={optIdx} label={opt} value={String(optIdx)} />
              ))}
            </RadioButton.Group>
          </Card.Content>
        </AppCard>
      ))}

      {questions.length > 0 ? (
        <AppButton loading={busy} disabled={busy} onPress={handleSubmitTest}>
          Submit Topic Test
        </AppButton>
      ) : null}

      {result ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">
              Step-by-Step Solutions ({result.score}/{result.total_questions})
            </Text>
            {result.results.map((r, i) => (
              <Text key={r.question_id} variant="bodySmall">
                Q{i + 1}: {r.is_correct ? '✓ Correct' : '✗ Incorrect'} — {r.step_by_step_solution}
              </Text>
            ))}
          </Card.Content>
        </AppCard>
      ) : null}

      {history.length > 0 ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">Recent Aptitude History</Text>
            {history.slice(0, 5).map((h) => (
              <Text key={h.id} variant="bodySmall">
                • {h.score}/{h.total_questions} ({h.time_taken_seconds}s)
                {h.company_tag ? ` • ${h.company_tag}` : ''} — {new Date(h.created_at).toLocaleDateString()}
              </Text>
            ))}
          </Card.Content>
        </AppCard>
      ) : null}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  exampleBox: { gap: 2, paddingVertical: spacing.xs },
});
