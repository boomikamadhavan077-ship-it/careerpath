import React, { useCallback, useEffect, useState } from 'react';
import * as DocumentPicker from 'expo-document-picker';
import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { StyleSheet, View } from 'react-native';
import { Card, Chip, ProgressBar, Text, useTheme } from 'react-native-paper';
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
import { API_BASE_URL, getAuthToken } from '../../src/services/apiClient';
import { resumeService } from '../../src/services/modules.service';
import { ResumeAnalysis, ResumeFile } from '../../src/types/modules';

export default function ResumeAnalyserScreen() {
  const theme = useTheme();
  const [files, setFiles] = useState<ResumeFile[]>([]);
  const [analyses, setAnalyses] = useState<ResumeAnalysis[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [activeAnalysis, setActiveAnalysis] = useState<ResumeAnalysis | null>(null);
  const [draftText, setDraftText] = useState('');

  const [jobTitle, setJobTitle] = useState('');
  const [company, setCompany] = useState('');
  const [jdText, setJdText] = useState('');

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [fileList, analysisList] = await Promise.all([
        resumeService.listFiles(),
        resumeService.listAnalyses(),
      ]);
      setFiles(fileList);
      setAnalyses(analysisList);
      if (fileList.length > 0) {
        setSelectedResumeId((prev) => prev ?? fileList[0].id);
      }
      if (analysisList.length > 0) {
        setActiveAnalysis((prev) => {
          if (prev) return prev;
          setDraftText(analysisList[0].improved_draft_text);
          return analysisList[0];
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load resume data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handlePickAndUpload = async () => {
    setError(null);
    setSuccess(null);
    try {
      const picked = await DocumentPicker.getDocumentAsync({
        type: [
          'application/pdf',
          'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        ],
        copyToCacheDirectory: true,
      });
      if (picked.canceled || !picked.assets?.length) return;
      const asset = picked.assets[0];
      setBusy(true);
      const uploaded = await resumeService.upload(
        asset.uri,
        asset.name,
        asset.mimeType || 'application/octet-stream',
        asset.file,
      );
      setSelectedResumeId(uploaded.id);
      setSuccess(`Uploaded "${uploaded.file_name}" privately.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload resume.');
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteResume = async (resumeId: string) => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await resumeService.deleteResume(resumeId);
      if (selectedResumeId === resumeId) {
        setSelectedResumeId(null);
      }
      setConfirmDeleteId(null);
      setSuccess('Resume deleted permanently from your private storage.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete resume.');
    } finally {
      setBusy(false);
    }
  };

  const handleAnalyse = async () => {
    setError(null);
    setSuccess(null);
    if (!selectedResumeId) {
      setError('Upload or select a resume first.');
      return;
    }
    if (jobTitle.trim().length < 2 || jdText.trim().length < 30) {
      setError('Enter a job title and paste at least 30 characters of the job description.');
      return;
    }
    setBusy(true);
    try {
      const result = await resumeService.analyse({
        resume_id: selectedResumeId,
        job_title: jobTitle.trim(),
        company: company.trim() || undefined,
        job_description_text: jdText.trim(),
      });
      setActiveAnalysis(result);
      setDraftText(result.improved_draft_text);
      setSuccess('Resume analysis complete.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleSaveDraft = async () => {
    if (!activeAnalysis) return;
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      const updated = await resumeService.updateDraft(activeAnalysis.id, draftText);
      setActiveAnalysis(updated);
      setSuccess('Improved draft saved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save draft.');
    } finally {
      setBusy(false);
    }
  };

  const handleDownloadDocx = async () => {
    if (!activeAnalysis) return;
    setError(null);
    setBusy(true);
    try {
      const token = await getAuthToken();
      const targetFile = new File(Paths.document, 'careerpath_resume_draft.docx');
      const download = await File.downloadFileAsync(
        `${API_BASE_URL}/api/v1/resume/analyses/${activeAnalysis.id}/download`,
        targetFile,
        { headers: { Authorization: `Bearer ${token}` }, idempotent: true },
      );
      if (await Sharing.isAvailableAsync()) {
        await Sharing.shareAsync(download.uri);
      } else {
        setSuccess(`Saved revised resume to ${download.uri}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to download DOCX draft.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading Resume Analyser..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">1. Upload Resume (PDF or DOCX)</Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            Stored privately in your account. Original resume files are always preserved.
          </Text>
          <AppButton icon="upload" loading={busy} disabled={busy} onPress={handlePickAndUpload}>
            Upload PDF / DOCX Resume
          </AppButton>

          {files.length === 0 ? (
            <EmptyState
              title="No resumes uploaded"
              description="Upload a text-based PDF or DOCX resume to start matching against job descriptions."
            />
          ) : (
            <View style={styles.section}>
              <View style={styles.chips}>
                {files.map((f) => (
                  <Chip
                    key={f.id}
                    selected={selectedResumeId === f.id}
                    onPress={() => {
                      setSelectedResumeId(f.id);
                      setConfirmDeleteId(null);
                    }}
                  >
                    {f.file_name}
                  </Chip>
                ))}
              </View>
              {selectedResumeId ? (
                confirmDeleteId === selectedResumeId ? (
                  <View style={styles.row}>
                    <AppButton
                      mode="outlined"
                      style={styles.flex}
                      onPress={() => setConfirmDeleteId(null)}
                      disabled={busy}
                    >
                      Cancel
                    </AppButton>
                    <AppButton
                      buttonColor={theme.colors.error}
                      style={styles.flex}
                      onPress={() => void handleDeleteResume(selectedResumeId)}
                      disabled={busy}
                    >
                      Confirm Delete
                    </AppButton>
                  </View>
                ) : (
                  <AppButton
                    mode="text"
                    textColor={theme.colors.error}
                    onPress={() => setConfirmDeleteId(selectedResumeId)}
                    disabled={busy}
                  >
                    Delete Selected Resume
                  </AppButton>
                )
              ) : null}
            </View>
          )}
        </Card.Content>
      </AppCard>

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">2. Paste Target Job Description</Text>
          <AppTextInput label="Target Job Title" value={jobTitle} onChangeText={setJobTitle} />
          <AppTextInput label="Company (Optional)" value={company} onChangeText={setCompany} />
          <AppTextInput
            label="Job Description"
            multiline
            numberOfLines={5}
            value={jdText}
            onChangeText={setJdText}
          />
          <AppButton loading={busy} disabled={busy} onPress={handleAnalyse}>
            Analyse Resume Match
          </AppButton>
        </Card.Content>
      </AppCard>

      {activeAnalysis ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleLarge">
              Estimated Compatibility: {activeAnalysis.estimated_score}%
            </Text>
            <ProgressBar progress={activeAnalysis.estimated_score / 100} />
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              {activeAnalysis.methodology_note}
            </Text>

            <Text variant="titleSmall">Matching Skills</Text>
            <View style={styles.chips}>
              {activeAnalysis.matching_skills.length ? (
                activeAnalysis.matching_skills.map((s) => <Chip key={s}>{s}</Chip>)
              ) : (
                <Text variant="bodySmall">None detected</Text>
              )}
            </View>

            <Text variant="titleSmall">Missing Relevant Skills</Text>
            <View style={styles.chips}>
              {activeAnalysis.missing_skills.length ? (
                activeAnalysis.missing_skills.map((s) => <Chip key={s}>{s}</Chip>)
              ) : (
                <Text variant="bodySmall">No major catalog skill gaps found</Text>
              )}
            </View>

            <Text variant="titleSmall">Missing Keywords</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              {activeAnalysis.missing_keywords.join(', ') || 'None'}
            </Text>

            <Text variant="titleSmall">Section Evaluation</Text>
            {Object.entries(activeAnalysis.section_feedback).map(([k, v]) => (
              <Text key={k} variant="bodySmall">
                • {k.replace(/_/g, ' ')}: {v}
              </Text>
            ))}

            <Text variant="titleSmall">Formatting & Recommendations</Text>
            {activeAnalysis.recommendations.map((rec, idx) => (
              <Text key={idx} variant="bodySmall">
                • {rec}
              </Text>
            ))}

            <Text variant="titleSmall">Editable Improved Draft</Text>
            <AppTextInput
              multiline
              numberOfLines={8}
              value={draftText}
              onChangeText={setDraftText}
            />
            <View style={styles.row}>
              <AppButton mode="outlined" style={styles.flex} onPress={handleSaveDraft} disabled={busy}>
                Save Draft
              </AppButton>
              <AppButton style={styles.flex} onPress={handleDownloadDocx} disabled={busy}>
                Download DOCX
              </AppButton>
            </View>
          </Card.Content>
        </AppCard>
      ) : null}

      {analyses.length > 1 ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">Analysis History ({analyses.length})</Text>
            {analyses.map((a) => (
              <Chip
                key={a.id}
                selected={activeAnalysis?.id === a.id}
                onPress={() => {
                  setActiveAnalysis(a);
                  setDraftText(a.improved_draft_text);
                }}
              >
                Score {a.estimated_score}% • {new Date(a.created_at).toLocaleDateString()}
              </Chip>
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
  row: { flexDirection: 'row', gap: spacing.sm },
  flex: { flex: 1 },
});
