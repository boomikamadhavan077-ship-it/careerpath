import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Chip, ProgressBar, Text, useTheme } from 'react-native-paper';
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
import { linkedinService } from '../../src/services/modules.service';
import { LinkedInContentItem, LinkedInProfileData } from '../../src/types/modules';

const GENERATORS: {
  key: 'headline' | 'about' | 'project' | 'experience' | 'post_project' | 'post_achievement';
  label: string;
}[] = [
  { key: 'headline', label: 'Headline' },
  { key: 'about', label: 'About' },
  { key: 'project', label: 'Project' },
  { key: 'experience', label: 'Experience' },
  { key: 'post_project', label: 'Project Post' },
  { key: 'post_achievement', label: 'Achievement Post' },
];

export default function LinkedInScreen() {
  const theme = useTheme();
  const [audit, setAudit] = useState<LinkedInProfileData | null>(null);
  const [contents, setContents] = useState<LinkedInContentItem[]>([]);

  const [headline, setHeadline] = useState('');
  const [aboutText, setAboutText] = useState('');
  const [skillsText, setSkillsText] = useState('');
  const [projectsText, setProjectsText] = useState('');
  const [experiencesText, setExperiencesText] = useState('');

  const [genType, setGenType] = useState<typeof GENERATORS[number]['key']>('headline');
  const [genContext, setGenContext] = useState('');
  const [scheduleDate, setScheduleDate] = useState('');
  const [editingMap, setEditingMap] = useState<Record<string, string>>({});
  const [scheduleMap, setScheduleMap] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const items = await linkedinService.listContent();
      setContents(items);
      const map: Record<string, string> = {};
      const sMap: Record<string, string> = {};
      items.forEach((i) => {
        map[i.id] = i.edited_text;
        sMap[i.id] = i.scheduled_date ?? '';
      });
      setEditingMap(map);
      setScheduleMap(sMap);

      try {
        const prof = await linkedinService.getProfile();
        setAudit(prof);
        setHeadline(prof.headline);
        setAboutText(prof.about_text);
        setSkillsText(prof.skills.join(', '));
        setProjectsText(prof.projects.join('\n'));
        setExperiencesText(prof.experiences.join('\n'));
      } catch {
        // Not saved yet
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load LinkedIn workspace.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSaveAudit = async () => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      const res = await linkedinService.saveProfile({
        headline,
        about_text: aboutText,
        skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
        projects: projectsText.split('\n').map((s) => s.trim()).filter(Boolean),
        experiences: experiencesText.split('\n').map((s) => s.trim()).filter(Boolean),
      });
      setAudit(res);
      setSuccess('LinkedIn profile audit updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save LinkedIn profile.');
    } finally {
      setBusy(false);
    }
  };

  const handleGenerate = async () => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await linkedinService.generate({
        content_type: genType,
        context_input: genContext,
        scheduled_date: scheduleDate.trim() || undefined,
      });
      setSuccess('Draft generated! Edit it below before posting.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate LinkedIn content.');
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateDraft = async (id: string, status: 'draft' | 'scheduled' | 'published') => {
    setError(null);
    setBusy(true);
    try {
      const nextDate = scheduleMap[id]?.trim() || undefined;
      await linkedinService.updateContent(id, {
        edited_text: editingMap[id],
        scheduled_date: nextDate,
        status: nextDate && status === 'draft' ? 'scheduled' : status,
      });
      setSuccess(`Updated draft (${nextDate && status === 'draft' ? 'scheduled' : status}).`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update draft.');
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteDraft = async (id: string) => {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await linkedinService.deleteContent(id);
      setSuccess('LinkedIn draft deleted.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete draft.');
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingView message="Loading LinkedIn tools..." />;

  return (
    <ScreenContainer>
      {error ? <ErrorState message={error} onRetry={() => void loadData()} /> : null}
      {success ? <SuccessBanner message={success} /> : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Paste Your LinkedIn Info (Manual & Private)</Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            CareerPath never accesses private LinkedIn data without an authorised integration.
          </Text>
          <AppTextInput label="Current Headline" value={headline} onChangeText={setHeadline} />
          <AppTextInput label="About Section" multiline numberOfLines={3} value={aboutText} onChangeText={setAboutText} />
          <AppTextInput label="Skills (comma-separated)" value={skillsText} onChangeText={setSkillsText} />
          <AppTextInput label="Projects (one per line)" multiline value={projectsText} onChangeText={setProjectsText} />
          <AppTextInput label="Experiences / Internships (one per line)" multiline value={experiencesText} onChangeText={setExperiencesText} />
          <AppButton loading={busy} disabled={busy} onPress={handleSaveAudit}>
            Run Profile Completeness Audit
          </AppButton>
        </Card.Content>
      </AppCard>

      {audit ? (
        <AppCard>
          <Card.Content style={styles.section}>
            <Text variant="titleMedium">Completeness: {audit.completeness_score}%</Text>
            <ProgressBar progress={audit.completeness_score / 100} />
            {audit.checklist.map((c) => (
              <Text key={c.item} variant="bodySmall">
                {c.done ? '✓' : '○'} {c.item}
              </Text>
            ))}
            {audit.recommended_skills.length > 0 ? (
              <>
                <Text variant="titleSmall">Recommended Skills for Your Role</Text>
                <View style={styles.chips}>
                  {audit.recommended_skills.map((s) => (
                    <Chip key={s}>{s}</Chip>
                  ))}
                </View>
              </>
            ) : null}
          </Card.Content>
        </AppCard>
      ) : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Content & Post Generator + Planner</Text>
          <View style={styles.chips}>
            {GENERATORS.map((g) => (
              <Chip key={g.key} selected={genType === g.key} onPress={() => setGenType(g.key)}>
                {g.label}
              </Chip>
            ))}
          </View>
          <AppTextInput
            label="Context (Project / Achievement / Experience summary)"
            multiline
            value={genContext}
            onChangeText={setGenContext}
          />
          <AppTextInput
            label="Schedule Date (Optional YYYY-MM-DD)"
            value={scheduleDate}
            onChangeText={setScheduleDate}
          />
          <AppButton loading={busy} disabled={busy} onPress={handleGenerate}>
            Generate Editable Draft
          </AppButton>
        </Card.Content>
      </AppCard>

      {contents.map((item) => (
        <AppCard key={item.id}>
          <Card.Content style={styles.section}>
            <View style={styles.rowBetween}>
              <Text variant="titleSmall">{item.title}</Text>
              <Chip compact>{item.status}</Chip>
            </View>
            <AppTextInput
              multiline
              numberOfLines={4}
              value={editingMap[item.id] ?? item.edited_text}
              onChangeText={(txt) => setEditingMap((prev) => ({ ...prev, [item.id]: txt }))}
            />
            <AppTextInput
              label="Planned Post Date (YYYY-MM-DD)"
              value={scheduleMap[item.id] ?? ''}
              onChangeText={(txt) => setScheduleMap((prev) => ({ ...prev, [item.id]: txt }))}
            />
            <View style={styles.rowBetween}>
              <AppButton mode="outlined" onPress={() => void handleUpdateDraft(item.id, 'draft')} disabled={busy}>
                Save / Schedule
              </AppButton>
              <AppButton onPress={() => void handleUpdateDraft(item.id, 'published')} disabled={busy}>
                Mark Used
              </AppButton>
            </View>
            <AppButton
              mode="text"
              textColor={theme.colors.error}
              onPress={() => void handleDeleteDraft(item.id)}
              disabled={busy}
            >
              Delete Draft
            </AppButton>
          </Card.Content>
        </AppCard>
      ))}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm },
});
