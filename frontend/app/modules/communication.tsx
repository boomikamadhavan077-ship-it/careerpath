import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioPlayer,
  useAudioPlayerStatus,
  useAudioRecorder,
  useAudioRecorderState,
} from 'expo-audio';
import * as DocumentPicker from 'expo-document-picker';
import { ScrollView, StyleSheet, View } from 'react-native';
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
import { communicationService } from '../../src/services/modules.service';
import { SpeakingAttemptItem, SpeakingChallengeDay } from '../../src/types/modules';

export default function CommunicationScreen() {
  const theme = useTheme();
  const [days, setDays] = useState<SpeakingChallengeDay[]>([]);
  const [selectedDay, setSelectedDay] = useState<number>(1);
  const [attempts, setAttempts] = useState<SpeakingAttemptItem[]>([]);
  const [transcriptNote, setTranscriptNote] = useState('');

  const audioRecorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const recorderState = useAudioRecorderState(audioRecorder);
  const audioPlayer = useAudioPlayer(null);
  const playerStatus = useAudioPlayerStatus(audioPlayer);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [recordedUri, setRecordedUri] = useState<string | null>(null);
  const [recordedDuration, setRecordedDuration] = useState<number>(60);
  const startTimeRef = useRef<number>(0);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [challengeDays, dayAttempts] = await Promise.all([
        communicationService.get30DayChallenge(),
        communicationService.listAttempts(selectedDay),
      ]);
      setDays(challengeDays);
      setAttempts(dayAttempts);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load 30-Day Challenge.');
    } finally {
      setLoading(false);
    }
  }, [selectedDay]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const startRecording = async () => {
    setError(null);
    try {
      const perm = await requestRecordingPermissionsAsync();
      if (!perm.granted) {
        setError('Microphone permission is required to record your speaking task.');
        return;
      }
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await audioRecorder.prepareToRecordAsync();
      audioRecorder.record();
      startTimeRef.current = Date.now();
      setRecordedUri(null);
    } catch {
      setError('Could not start audio recording on this device.');
    }
  };

  const stopRecording = async () => {
    if (!recorderState.isRecording) return;
    try {
      await audioRecorder.stop();
      const uri = audioRecorder.uri;
      const secs = Math.max(5, Math.round((Date.now() - startTimeRef.current) / 1000));
      setRecordedDuration(secs);
      setRecordedUri(uri);
    } catch {
      setError('Failed to stop recording cleanly.');
    }
  };

  const submitRecording = async (
    uri: string,
    fileName: string,
    mime: string,
    mediaType: 'audio' | 'video',
    webFile?: File,
  ) => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await communicationService.uploadAttempt({
        dayNumber: selectedDay,
        mediaType,
        durationSeconds: recordedDuration,
        fileUri: uri,
        fileName,
        mimeType: mime,
        webFile,
        transcriptOverride: transcriptNote.trim() || undefined,
      });
      setRecordedUri(null);
      setTranscriptNote('');
      setSuccess('Recording uploaded privately and queued for speech analysis.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload recording.');
    } finally {
      setBusy(false);
    }
  };

  const handleTogglePlayback = async (id: string, localUri?: string) => {
    setError(null);
    try {
      if (playingId === id && playerStatus.playing) {
        audioPlayer.pause();
        return;
      }
      let targetUri = localUri;
      if (!targetUri) {
        const res = await communicationService.getMediaUrl(id);
        if (!res.signed_url) {
          setError('Signed playback URL is unavailable in local fallback storage mode.');
          return;
        }
        targetUri = res.signed_url;
      }
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      audioPlayer.replace({ uri: targetUri });
      audioPlayer.play();
      setPlayingId(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Audio playback failed.');
    }
  };

  const pickExistingFile = async () => {
    const picked = await DocumentPicker.getDocumentAsync({
      type: ['audio/*', 'video/*'],
      copyToCacheDirectory: true,
    });
    if (picked.canceled || !picked.assets?.length) return;
    const asset = picked.assets[0];
    const isVideo = (asset.mimeType || '').startsWith('video') || /\.(mp4|mov|webm)$/i.test(asset.name);
    await submitRecording(
      asset.uri,
      asset.name,
      asset.mimeType || (isVideo ? 'video/mp4' : 'audio/mp4'),
      isVideo ? 'video' : 'audio',
      asset.file,
    );
  };

  const handleDelete = async (id: string) => {
    setBusy(true);
    try {
      await communicationService.deleteAttempt(id);
      setSuccess('Recording deleted permanently.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading 30-Day Communication Challenge..." />;

  const activeDay = days.find((d) => d.day_number === selectedDay);

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <View style={styles.section}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
          {days.map((d) => (
            <Chip
              key={d.day_number}
              selected={selectedDay === d.day_number}
              onPress={() => setSelectedDay(d.day_number)}
            >
              Day {d.day_number}
            </Chip>
          ))}
        </ScrollView>
        <View style={styles.rowBetween}>
          <AppButton
            mode="text"
            compact
            onPress={() => setSelectedDay((p) => Math.max(1, p - 1))}
          >
            Prev Day
          </AppButton>
          <AppButton
            mode="text"
            compact
            onPress={() => setSelectedDay((p) => Math.min(30, p + 1))}
          >
            Next Day ({selectedDay}/30)
          </AppButton>
        </View>
      </View>

      {activeDay ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">{activeDay.title}</Text>
            <Text variant="bodyMedium">{activeDay.topic_prompt}</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
              Grammar Focus: {activeDay.grammar_focus}
            </Text>
            <Text variant="bodySmall">
              Target Vocabulary: {activeDay.target_vocabulary.join(', ')}
            </Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              Structure: {activeDay.sample_structure}
            </Text>
          </Card.Content>
        </AppCard>
      ) : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Record or Upload Attempt</Text>
          <AppTextInput
            label="Optional Self-Transcript (if testing without local Whisper)"
            multiline
            value={transcriptNote}
            onChangeText={setTranscriptNote}
          />
          {recorderState.isRecording ? (
            <AppButton buttonColor={theme.colors.error} onPress={stopRecording}>
              Stop Recording
            </AppButton>
          ) : (
            <AppButton icon="microphone" onPress={startRecording}>
              Record 2-3 Min Audio
            </AppButton>
          )}
          {recordedUri ? (
            <View style={styles.section}>
              <AppButton
                mode="outlined"
                icon={playingId === 'local' && playerStatus.playing ? 'pause' : 'play'}
                onPress={() => void handleTogglePlayback('local', recordedUri)}
              >
                {playingId === 'local' && playerStatus.playing ? 'Pause Preview' : 'Play Recorded Audio'}
              </AppButton>
              <AppButton
                loading={busy}
                disabled={busy}
                onPress={() =>
                  void submitRecording(recordedUri, `day_${selectedDay}.m4a`, 'audio/mp4', 'audio')
                }
              >
                Upload Recorded Audio ({recordedDuration}s)
              </AppButton>
            </View>
          ) : null}
          <AppButton mode="outlined" onPress={pickExistingFile} disabled={busy}>
            Upload Existing Audio / Video
          </AppButton>
        </Card.Content>
      </AppCard>

      {attempts.map((att) => (
        <AppCard key={att.id}>
          <Card.Content style={styles.section}>
            <View style={styles.rowBetween}>
              <Text variant="titleSmall">
                Attempt #{att.attempt_number} ({att.media_type})
              </Text>
              <Chip compact>{att.processing_status}</Chip>
            </View>
            {att.feedback ? (
              <>
                <Text variant="bodySmall">
                  WPM: {att.feedback.wpm} • Fillers: {att.feedback.filler_word_count} • Completeness:{' '}
                  {att.feedback.sentence_completeness_score}%
                </Text>
                {att.feedback.transcript ? (
                  <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                    Transcript: {att.feedback.transcript}
                  </Text>
                ) : null}
                {att.comparison_with_previous ? (
                  <Text variant="bodySmall" style={{ color: theme.colors.secondary }}>
                    vs Previous: WPM {att.comparison_with_previous.wpm_delta >= 0 ? '+' : ''}
                    {att.comparison_with_previous.wpm_delta}, Fillers{' '}
                    {att.comparison_with_previous.filler_delta >= 0 ? '+' : ''}
                    {att.comparison_with_previous.filler_delta}
                  </Text>
                ) : null}
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  {att.feedback.limitations_disclaimer}
                </Text>
              </>
            ) : (
              <AppButton mode="text" onPress={() => void loadData()}>
                Refresh Analysis Status
              </AppButton>
            )}
            <View style={styles.rowBetween}>
              <AppButton
                mode="outlined"
                compact
                icon={playingId === att.id && playerStatus.playing ? 'pause' : 'play'}
                onPress={() => void handleTogglePlayback(att.id)}
              >
                {playingId === att.id && playerStatus.playing ? 'Pause' : 'Play Recording'}
              </AppButton>
              <AppButton
                mode="text"
                textColor={theme.colors.error}
                onPress={() => void handleDelete(att.id)}
                disabled={busy}
              >
                Delete Permanently
              </AppButton>
            </View>
          </Card.Content>
        </AppCard>
      ))}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', width: '100%' },
});
