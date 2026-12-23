import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Chip, SegmentedButtons, Text, useTheme } from 'react-native-paper';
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
import { programmingService } from '../../src/services/modules.service';
import {
  CodingProblemItem,
  CodingSubmissionItem,
  LearningModuleItem,
  ProgrammingLanguageItem,
} from '../../src/types/modules';

export default function ProgrammingScreen() {
  const theme = useTheme();
  const [tab, setTab] = useState<'learn' | 'sandbox'>('learn');
  const [languages, setLanguages] = useState<ProgrammingLanguageItem[]>([]);
  const [modules, setModules] = useState<LearningModuleItem[]>([]);
  const [problems, setProblems] = useState<CodingProblemItem[]>([]);
  const [selectedLangId, setSelectedLangId] = useState<string | null>(null);

  const [selectedProblem, setSelectedProblem] = useState<CodingProblemItem | null>(null);
  const [codeLang, setCodeLang] = useState<'python' | 'cpp' | 'c' | 'java' | 'javascript'>('python');
  const [codeText, setCodeText] = useState('');
  const [submission, setSubmission] = useState<CodingSubmissionItem | null>(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [langs, mods, probs] = await Promise.all([
        programmingService.listLanguages(),
        programmingService.listModules(selectedLangId ?? undefined),
        programmingService.listProblems(),
      ]);
      setLanguages(langs);
      setModules(mods);
      setProblems(probs);
      if (probs.length > 0) {
        setSelectedProblem((prev) => {
          if (prev) return prev;
          setCodeText(probs[0].starter_code.python ?? '');
          return probs[0];
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load programming modules.');
    } finally {
      setLoading(false);
    }
  }, [selectedLangId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCompleteLesson = async (modId: string) => {
    setBusy(true);
    setError(null);
    try {
      await programmingService.completeModule(modId);
      setSuccess('Lesson marked as completed.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not mark lesson complete.');
    } finally {
      setBusy(false);
    }
  };

  const handleRunSandbox = async () => {
    if (!selectedProblem) return;
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      const res = await programmingService.submitSolution({
        problem_id: selectedProblem.id,
        language: codeLang,
        source_code: codeText,
      });
      setSubmission(res);
      setSuccess(`Sandbox Status: ${res.execution_status} (${res.passed_count}/${res.total_count} passed)`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sandbox execution failed.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading Programming & Coding..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <SegmentedButtons
        value={tab}
        onValueChange={(v) => setTab(v as 'learn' | 'sandbox')}
        buttons={[
          { value: 'learn', label: 'Role Paths & Lessons' },
          { value: 'sandbox', label: 'Coding Sandbox' },
        ]}
      />

      {tab === 'learn' ? (
        <>
          <View style={styles.chips}>
            <Chip selected={!selectedLangId} onPress={() => setSelectedLangId(null)}>
              All Languages
            </Chip>
            {languages.map((l) => (
              <Chip
                key={l.id}
                selected={selectedLangId === l.id}
                onPress={() => setSelectedLangId(l.id)}
              >
                {l.name}
              </Chip>
            ))}
          </View>

          {modules.map((m) => (
            <AppCard key={m.id}>
              <Card.Content style={styles.section}>
                <View style={styles.rowBetween}>
                  <Text variant="titleMedium" style={styles.flex}>
                    {m.title}
                  </Text>
                  <Chip compact>{m.is_completed ? 'Completed' : 'Pending'}</Chip>
                </View>
                <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
                  Roles: {m.role_tags.join(', ')}
                </Text>
                <Text variant="bodySmall">{m.concept_explanation}</Text>
                <CodeBlock>{m.source_code}</CodeBlock>
                {m.line_by_line_explanation.map((line, i) => (
                  <Text key={i} variant="bodySmall">
                    • {line}
                  </Text>
                ))}
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  Expected Output: {m.expected_output}
                </Text>
                <Text variant="bodySmall">Common Mistakes: {m.common_mistakes.join(' | ')}</Text>
                {!m.is_completed ? (
                  <AppButton mode="outlined" onPress={() => void handleCompleteLesson(m.id)} disabled={busy}>
                    Mark Lesson Completed
                  </AppButton>
                ) : null}
              </Card.Content>
            </AppCard>
          ))}
        </>
      ) : (
        <>
          <View style={styles.chips}>
            {problems.map((p) => (
              <Chip
                key={p.id}
                selected={selectedProblem?.id === p.id}
                onPress={() => {
                  setSelectedProblem(p);
                  setCodeText(p.starter_code[codeLang] ?? '');
                }}
              >
                {p.title} ({p.difficulty})
              </Chip>
            ))}
          </View>

          {selectedProblem ? (
            <AppCard>
              <Card.Content style={styles.section}>
                <Text variant="titleMedium">{selectedProblem.title}</Text>
                <Text variant="bodySmall">{selectedProblem.problem_statement}</Text>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  Input: {selectedProblem.input_format} | Output: {selectedProblem.output_format} | Constraints:{' '}
                  {selectedProblem.constraints}
                </Text>
                <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
                  Executed safely via isolated Judge0 sandbox (never on main server).
                </Text>
                <View style={styles.chips}>
                  {(['python', 'cpp', 'c', 'java', 'javascript'] as const).map((lang) => (
                    <Chip
                      key={lang}
                      selected={codeLang === lang}
                      onPress={() => {
                        setCodeLang(lang);
                        if (selectedProblem.starter_code[lang]) {
                          setCodeText(selectedProblem.starter_code[lang]);
                        }
                      }}
                    >
                      {lang}
                    </Chip>
                  ))}
                </View>
                <AppTextInput
                  label="Source Code"
                  multiline
                  numberOfLines={8}
                  value={codeText}
                  onChangeText={setCodeText}
                />
                <AppButton loading={busy} disabled={busy} onPress={handleRunSandbox}>
                  Submit to Isolated Sandbox
                </AppButton>
                {submission ? (
                  <Text variant="bodySmall">
                    Status: {submission.execution_status} | Passed: {submission.passed_count}/
                    {submission.total_count} | Output: {submission.stdout || submission.stderr}
                  </Text>
                ) : null}
              </Card.Content>
            </AppCard>
          ) : null}
        </>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm },
  flex: { flex: 1 },
});
