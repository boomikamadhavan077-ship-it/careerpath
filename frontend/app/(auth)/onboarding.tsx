import React, { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { Href, router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Chip, SegmentedButtons, Switch, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppCard,
  AppTextInput,
  ErrorState,
  ScreenContainer,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { useAuth } from '../../src/context/AuthContext';
import { profileService } from '../../src/services/profile.service';
import { SkillLevel } from '../../src/types/profile';

const JOB_ROLES = [
  'Data Analyst',
  'Business Intelligence Analyst',
  'Software Developer',
  'Backend Developer',
  'Full Stack Developer',
];

const LANGUAGES = ['Python', 'Java', 'C++', 'C', 'JavaScript', 'SQL'];
const EDUCATION_LEVELS = ['Undergraduate', 'Postgraduate', 'Graduate'];

interface OnboardingForm {
  full_name: string;
  education_level: string;
  degree: string;
  department: string;
  college_name: string;
  graduation_year: string;
  target_job_role: string;
  preferred_language: string;
  skill_level: SkillLevel;
  daily_prep_minutes: string;
  target_companies_text: string;
  ai_processing_consent: boolean;
}

export default function OnboardingScreen() {
  const theme = useTheme();
  const { user, profile, refreshProfile } = useAuth();
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<OnboardingForm>({
    defaultValues: {
      full_name:
        profile?.full_name ||
        (typeof user?.user_metadata?.full_name === 'string' ? user.user_metadata.full_name : ''),
      education_level: profile?.education_level || 'Undergraduate',
      degree: profile?.degree || 'B.Tech',
      department: profile?.department || 'AI and Data Science',
      college_name: profile?.college_name || '',
      graduation_year: profile?.graduation_year ? String(profile.graduation_year) : '2027',
      target_job_role: profile?.preferences?.target_job_role || 'Data Analyst',
      preferred_language: profile?.preferences?.preferred_language || 'Python',
      skill_level: profile?.preferences?.skill_level || 'Beginner',
      daily_prep_minutes: profile?.preferences?.daily_prep_minutes
        ? String(profile.preferences.daily_prep_minutes)
        : '60',
      target_companies_text: profile?.preferences?.target_companies?.join(', ') || '',
      ai_processing_consent: profile?.ai_processing_consent ?? false,
    },
  });

  const selectedEducation = watch('education_level');
  const selectedRole = watch('target_job_role');
  const selectedLang = watch('preferred_language');

  const onSubmit = async (values: OnboardingForm) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const companies = values.target_companies_text
        .split(',')
        .map((c) => c.trim())
        .filter(Boolean);

      await profileService.completeOnboarding({
        full_name: values.full_name.trim(),
        email: user?.email,
        education_level: values.education_level,
        degree: values.degree.trim(),
        department: values.department.trim(),
        college_name: values.college_name.trim() || null,
        graduation_year: Number(values.graduation_year),
        target_job_role: values.target_job_role,
        preferred_language: values.preferred_language,
        skill_level: values.skill_level,
        daily_prep_minutes: Number(values.daily_prep_minutes),
        target_companies: companies,
        theme_preference: 'system',
        ai_processing_consent: values.ai_processing_consent,
      });

      await refreshProfile();
      router.replace('/(tabs)/home');
    } catch (err) {
      setServerError(err instanceof Error ? err.message : 'Failed to save onboarding profile.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.bold}>
          Personalise CareerPath
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Tell us about your background and target role to tailor your preparation roadmap.
        </Text>
      </View>

      {serverError ? <ErrorState message={serverError} /> : null}

      <Controller
        control={control}
        name="full_name"
        rules={{ required: 'Full name is required', minLength: { value: 2, message: 'Too short' } }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Full Name"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.full_name?.message}
          />
        )}
      />

      <Text variant="labelLarge">Education Level</Text>
      <View style={styles.chipWrap}>
        {EDUCATION_LEVELS.map((lvl) => (
          <Chip
            key={lvl}
            selected={selectedEducation === lvl}
            onPress={() => setValue('education_level', lvl)}
          >
            {lvl}
          </Chip>
        ))}
      </View>

      <Controller
        control={control}
        name="degree"
        rules={{ required: 'Degree is required' }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Degree (e.g., B.Tech, B.E, MCA)"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.degree?.message}
          />
        )}
      />

      <Controller
        control={control}
        name="department"
        rules={{ required: 'Department is required' }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Department / Major"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.department?.message}
          />
        )}
      />

      <Controller
        control={control}
        name="college_name"
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="College Name (Optional)"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
          />
        )}
      />

      <Controller
        control={control}
        name="graduation_year"
        rules={{
          required: 'Graduation year is required',
          validate: (v) => {
            const num = Number(v);
            return (num >= 1990 && num <= 2040) || 'Enter a year between 1990 and 2040';
          },
        }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Graduation Year"
            keyboardType="numeric"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.graduation_year?.message}
          />
        )}
      />

      <Text variant="labelLarge">Target Job Role</Text>
      <View style={styles.chipWrap}>
        {JOB_ROLES.map((role) => (
          <Chip
            key={role}
            selected={selectedRole === role}
            onPress={() => setValue('target_job_role', role)}
          >
            {role}
          </Chip>
        ))}
      </View>

      <Text variant="labelLarge">Preferred Programming Language</Text>
      <View style={styles.chipWrap}>
        {LANGUAGES.map((lang) => (
          <Chip
            key={lang}
            selected={selectedLang === lang}
            onPress={() => setValue('preferred_language', lang)}
          >
            {lang}
          </Chip>
        ))}
      </View>

      <Text variant="labelLarge">Current Skill Level</Text>
      <Controller
        control={control}
        name="skill_level"
        render={({ field: { value, onChange } }) => (
          <SegmentedButtons
            value={value}
            onValueChange={(v) => onChange(v as SkillLevel)}
            buttons={[
              { value: 'Beginner', label: 'Beginner' },
              { value: 'Intermediate', label: 'Intermediate' },
              { value: 'Advanced', label: 'Advanced' },
            ]}
          />
        )}
      />

      <Controller
        control={control}
        name="daily_prep_minutes"
        rules={{
          required: 'Daily prep time is required',
          validate: (v) => {
            const num = Number(v);
            return (num >= 10 && num <= 600) || 'Choose between 10 and 600 minutes';
          },
        }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Daily Preparation Time (minutes)"
            keyboardType="numeric"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.daily_prep_minutes?.message}
          />
        )}
      />

      <Controller
        control={control}
        name="target_companies_text"
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Target Companies (Optional, comma-separated)"
            placeholder="e.g., Zoho, TCS, Infosys"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
          />
        )}
      />

      <AppCard>
        <View style={styles.consentRow}>
          <View style={styles.flex}>
            <Text variant="titleSmall">Optional External AI Processing Consent</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              Allow CareerPath to send submitted resume/speech text to configured external AI APIs for enhanced suggestions. Core local/rule-based analysis still works if disabled.
            </Text>
          </View>
          <Controller
            control={control}
            name="ai_processing_consent"
            render={({ field: { value, onChange } }) => (
              <Switch value={value} onValueChange={onChange} />
            )}
          />
        </View>
      </AppCard>

      <AppButton mode="text" onPress={() => router.push('/modules/privacy' as Href)}>
        Read Privacy & Data Controls
      </AppButton>

      <AppButton loading={submitting} disabled={submitting} onPress={() => void handleSubmit(onSubmit)()}>
        Save & Continue
      </AppButton>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    marginTop: spacing.sm,
    gap: spacing.xs,
  },
  bold: {
    fontWeight: '700',
  },
  chipWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs,
  },
  consentRow: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: spacing.md,
    gap: spacing.md,
  },
  flex: {
    flex: 1,
    gap: spacing.xs,
  },
});
