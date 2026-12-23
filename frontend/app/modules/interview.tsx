import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Chip, Text, useTheme } from 'react-native-paper';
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
import { interviewService } from '../../src/services/modules.service';
import { InterviewAttemptItem, InterviewQuestionItem } from '../../src/types/modules';

const CATEGORIES = [
  'All',
  'Self-Introduction',
  'HR',
  'Technical',
  'Project-Based',
  'Behavioural',
  'Situational',
  'Company-Specific',
];

export default function InterviewScreen() {
  const theme = useTheme();
  const [category, setCategory] = useState('All');
  const [questions, setQuestions] = useState<InterviewQuestionItem[]>([]);
  const [history, setHistory] = useState<InterviewAttemptItem[]>([]);
  const [revealedIds, setRevealedIds] = useState<Record<string, boolean>>({});

  const [projectTitle, setProjectTitle] = useState('');
  const [prompt, setPrompt] = useState('Walk me through the architecture and impact of your main project.');
  const [answer, setAnswer] = useState('');

  const [mockRole, setMockRole] = useState('Software Developer');
  const [mockDifficulty, setMockDifficulty] = useState<'Beginner' | 'Intermediate' | 'Advanced'>('Beginner');
  const [mockSession, setMockSession] = useState<{ id: string; role: string; category: string; difficulty: string } | null>(null);
  const [mockIndex, setMockIndex] = useState(0);
  const [mockAnswer, setMockAnswer] = useState('');
  const [mockFeedback, setMockFeedback] = useState<InterviewAttemptItem | null>(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [qs, hist] = await Promise.all([
        interviewService.listQuestions(category === 'All' ? undefined : category),
        interviewService.listHistory(),
      ]);
      setQuestions(qs);
      setHistory(hist);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load interview bank.');
    } finally {
      setLoading(false);
    }
  }, [category]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSubmitPractice = async () => {
    setError(null);
    setSuccess(null);
    if (answer.trim().length < 15) {
      setError('Write at least 15 characters to evaluate your STAR structure.');
      return;
    }
    setBusy(true);
    try {
      const res = await interviewService.submitProjectPractice({
        custom_project_title: projectTitle.trim() || undefined,
        question_prompt: prompt.trim(),
        user_answer: answer.trim(),
      });
      setSuccess(`Evaluated response — Score: ${res.score}/100`);
      setAnswer('');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not evaluate answer.');
    } finally {
      setBusy(false);
    }
  };

  const handleStartMock = async () => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      const session = await interviewService.startMock({
        role: mockRole,
        category: category === 'All' ? 'Technical' : category,
        difficulty: mockDifficulty,
      });
      setMockSession(session);
      setMockIndex(0);
      setMockAnswer('');
      setMockFeedback(null);
      setSuccess(`Started ${session.difficulty} mock session for ${session.role}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start mock interview.');
    } finally {
      setBusy(false);
    }
  };

  const currentMockQuestion = questions.length > 0 ? questions[mockIndex % questions.length] : null;

  const handleSubmitMockAnswer = async () => {
    if (!mockSession) return;
    setError(null);
    setSuccess(null);
    if (mockAnswer.trim().length < 15) {
      setError('Write at least 15 characters for your mock interview answer.');
      return;
    }
    setBusy(true);
    try {
      const res = await interviewService.submitMockAnswer(mockSession.id, {
        question_id: currentMockQuestion?.id,
        question_prompt:
          currentMockQuestion?.question_text ||
          `Explain a key ${mockSession.category} concept for ${mockSession.role}.`,
        user_answer: mockAnswer.trim(),
      });
      setMockFeedback(res);
      setMockAnswer('');
      setMockIndex((prev) => prev + 1);
      setSuccess(`Mock answer evaluated — Score: ${res.score}/100`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit mock answer.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading Interview Prep..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <View style={styles.chips}>
        {CATEGORIES.map((cat) => (
          <Chip key={cat} selected={category === cat} onPress={() => setCategory(cat)}>
            {cat}
          </Chip>
        ))}
      </View>

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Timed Mock Interview Session</Text>
          <View style={styles.chips}>
            {(['Software Developer', 'Data Analyst', 'Backend Developer'] as const).map((r) => (
              <Chip key={r} selected={mockRole === r} onPress={() => setMockRole(r)}>
                {r}
              </Chip>
            ))}
          </View>
          <View style={styles.chips}>
            {(['Beginner', 'Intermediate', 'Advanced'] as const).map((diff) => (
              <Chip key={diff} selected={mockDifficulty === diff} onPress={() => setMockDifficulty(diff)}>
                {diff}
              </Chip>
            ))}
          </View>
          {!mockSession ? (
            <AppButton loading={busy} disabled={busy} onPress={handleStartMock}>
              Start Mock Session
            </AppButton>
          ) : (
            <View style={styles.section}>
              <Text variant="labelLarge" style={{ color: theme.colors.secondary }}>
                Active Session: {mockSession.role} • {mockSession.category} • Q#{mockIndex + 1}
              </Text>
              <Text variant="titleSmall">
                {currentMockQuestion?.question_text ||
                  `Explain a key ${mockSession.category} problem you solved for ${mockSession.role}.`}
              </Text>
              <AppTextInput
                label="Your Mock Interview Response"
                multiline
                numberOfLines={4}
                value={mockAnswer}
                onChangeText={setMockAnswer}
              />
              <View style={styles.rowBetween}>
                <AppButton mode="outlined" onPress={() => setMockSession(null)} disabled={busy}>
                  End Session
                </AppButton>
                <AppButton loading={busy} disabled={busy} onPress={handleSubmitMockAnswer}>
                  Submit Mock Answer
                </AppButton>
              </View>
              {mockFeedback ? (
                <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
                  Last Mock Score: {mockFeedback.score}/100 —{' '}
                  {(mockFeedback.feedback.suggestions ?? [])[0] || 'Keep practising with metrics.'}
                </Text>
              ) : null}
            </View>
          )}
        </Card.Content>
      </AppCard>

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">STAR & Project Explanation Practice</Text>
          <AppTextInput
            label="Your Project Name (Optional)"
            value={projectTitle}
            onChangeText={setProjectTitle}
          />
          <AppTextInput label="Interview Prompt" value={prompt} onChangeText={setPrompt} />
          <AppTextInput
            label="Your Answer (Situation -> Task -> Action -> Result)"
            multiline
            numberOfLines={4}
            value={answer}
            onChangeText={setAnswer}
          />
          <AppButton loading={busy} disabled={busy} onPress={handleSubmitPractice}>
            Evaluate STAR Structure
          </AppButton>
        </Card.Content>
      </AppCard>

      <Text variant="titleMedium">Curated Questions ({questions.length})</Text>
      {questions.map((q) => {
        const shown = Boolean(revealedIds[q.id]);
        return (
          <AppCard key={q.id}>
            <Card.Content style={styles.section}>
              <View style={styles.rowBetween}>
                <Chip compact>{q.category}</Chip>
                <Chip compact>{q.difficulty}</Chip>
              </View>
              <Text variant="titleSmall">{q.question_text}</Text>
              {q.company_tag ? (
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  Indicative pattern ({q.company_tag}) — not guaranteed current questions.
                </Text>
              ) : null}
              <View style={styles.rowBetween}>
                <AppButton
                  mode="outlined"
                  onPress={() => setRevealedIds((p) => ({ ...p, [q.id]: !shown }))}
                >
                  {shown ? 'Hide Model Answer' : 'View Model Answer'}
                </AppButton>
                <AppButton mode="text" onPress={() => setPrompt(q.question_text)}>
                  Practise This
                </AppButton>
              </View>
              {shown ? (
                <View style={styles.answerBox}>
                  <Text variant="bodySmall">{q.model_answer}</Text>
                  <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
                    Why it works: {q.explanation}
                  </Text>
                </View>
              ) : null}
            </Card.Content>
          </AppCard>
        );
      })}

      {history.length > 0 ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">Recent Practice Feedback</Text>
            {history.slice(0, 5).map((h) => (
              <View key={h.id} style={styles.histItem}>
                <Text variant="labelLarge">
                  Score: {h.score}/100 • {h.custom_project_title || h.question_prompt}
                </Text>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  STAR detected: S({h.star_breakdown.situation ? '✓' : '✗'}) T(
                  {h.star_breakdown.task ? '✓' : '✗'}) A({h.star_breakdown.action ? '✓' : '✗'}) R(
                  {h.star_breakdown.result ? '✓' : '✗'})
                </Text>
                {(h.feedback.suggestions ?? []).map((s, idx) => (
                  <Text key={idx} variant="bodySmall">
                    • {s}
                  </Text>
                ))}
              </View>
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
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm },
  answerBox: { gap: spacing.xs, paddingTop: spacing.xs },
  histItem: { gap: 2, paddingVertical: spacing.xs },
});
