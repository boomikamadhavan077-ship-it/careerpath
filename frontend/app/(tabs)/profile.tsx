import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Modal, Portal, SegmentedButtons, Switch, Text, useTheme } from 'react-native-paper';
import { Href, router } from 'expo-router';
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
import { useAuth } from '../../src/context/AuthContext';
import { useAppTheme } from '../../src/context/ThemeContext';
import { profileService } from '../../src/services/profile.service';
import { isSupabaseConfigured, supabase } from '../../src/services/supabase';
import { ThemePreference } from '../../src/types/profile';

export default function ProfileScreen() {
  const theme = useTheme();
  const { profile, loading, refreshProfile, signOut } = useAuth();
  const { preference, setThemePreference } = useAppTheme();

  const [fullName, setFullName] = useState(profile?.full_name ?? '');
  const [targetRole, setTargetRole] = useState(profile?.preferences?.target_job_role ?? '');
  const [dailyMinutes, setDailyMinutes] = useState(
    String(profile?.preferences?.daily_prep_minutes ?? 60),
  );
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [changingPassword, setChangingPassword] = useState(false);

  const [reauthVisible, setReauthVisible] = useState(false);
  const [reauthPassword, setReauthPassword] = useState('');

  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  useEffect(() => {
    if (profile) {
      setFullName(profile.full_name ?? '');
      setTargetRole(profile.preferences?.target_job_role ?? '');
      setDailyMinutes(String(profile.preferences?.daily_prep_minutes ?? 60));
    }
  }, [profile]);

  if (loading || !profile) {
    return <LoadingView message="Loading profile..." />;
  }

  const handleSave = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);
    const parsedMinutes = Number(dailyMinutes);
    if (!fullName.trim() || fullName.trim().length < 2) {
      setErrorMessage('Full name must be at least 2 characters.');
      return;
    }
    if (Number.isNaN(parsedMinutes) || parsedMinutes < 10 || parsedMinutes > 600) {
      setErrorMessage('Daily preparation time must be between 10 and 600 minutes.');
      return;
    }

    setSaving(true);
    try {
      await profileService.updateProfile({
        full_name: fullName.trim(),
        target_job_role: targetRole.trim() || 'Software Developer',
        daily_prep_minutes: parsedMinutes,
        theme_preference: preference,
      });
      await refreshProfile();
      setSuccessMessage('Profile updated successfully.');
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Failed to update profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleConsentToggle = async (nextValue: boolean) => {
    setErrorMessage(null);
    try {
      await profileService.updateConsent(nextValue);
      await refreshProfile();
      setSuccessMessage('AI privacy preference updated.');
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Could not update consent setting.');
    }
  };

  const handleThemeChange = async (nextPref: ThemePreference) => {
    setThemePreference(nextPref);
    try {
      await profileService.updateProfile({ theme_preference: nextPref });
    } catch {
      // Theme remains applied locally even if offline
    }
  };

  const handleChangePassword = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);
    if (!currentPassword) {
      setErrorMessage('Enter your current password to verify your identity.');
      return;
    }
    if (newPassword.length < 8) {
      setErrorMessage('New password must be at least 8 characters.');
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setErrorMessage('New password and confirmation do not match.');
      return;
    }
    if (!isSupabaseConfigured) {
      setErrorMessage('Password updates require a configured Supabase project.');
      return;
    }
    setChangingPassword(true);
    try {
      const { error: reauthErr } = await supabase.auth.signInWithPassword({
        email: profile.email,
        password: currentPassword,
      });
      if (reauthErr) {
        setErrorMessage('Current password is incorrect.');
        return;
      }
      const { error: updateErr } = await supabase.auth.updateUser({ password: newPassword });
      if (updateErr) {
        setErrorMessage(updateErr.message);
        return;
      }
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      setSuccessMessage('Password updated successfully.');
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Failed to change password.');
    } finally {
      setChangingPassword(false);
    }
  };

  const openDeleteConfirmation = () => {
    setErrorMessage(null);
    setReauthPassword('');
    setReauthVisible(true);
  };

  const handleConfirmDeleteAccount = async () => {
    setErrorMessage(null);
    if (!reauthPassword.trim()) {
      setErrorMessage('Enter your password to confirm account deletion.');
      return;
    }
    setDeleting(true);
    try {
      if (isSupabaseConfigured) {
        const { error: reauthErr } = await supabase.auth.signInWithPassword({
          email: profile.email,
          password: reauthPassword,
        });
        if (reauthErr) {
          setErrorMessage('Incorrect password. Account deletion cancelled.');
          return;
        }
      }
      await profileService.deleteAccount();
      setReauthVisible(false);
      await signOut();
      router.replace('/(auth)/welcome');
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Account deletion failed.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineSmall" style={styles.bold}>
          Profile & Settings
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          {profile.email}
        </Text>
      </View>

      {errorMessage ? <ErrorState message={errorMessage} /> : null}
      {successMessage ? <SuccessBanner message={successMessage} /> : null}

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Personal Details</Text>
          <AppTextInput label="Full Name" value={fullName} onChangeText={setFullName} />
          <AppTextInput label="Target Job Role" value={targetRole} onChangeText={setTargetRole} />
          <AppTextInput
            label="Daily Prep Time (minutes)"
            keyboardType="numeric"
            value={dailyMinutes}
            onChangeText={setDailyMinutes}
          />
          <AppButton loading={saving} disabled={saving} onPress={handleSave}>
            Save Changes
          </AppButton>
        </Card.Content>
      </AppCard>

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Appearance</Text>
          <SegmentedButtons
            value={preference}
            onValueChange={(v) => void handleThemeChange(v as ThemePreference)}
            buttons={[
              { value: 'light', label: 'Light' },
              { value: 'dark', label: 'Dark' },
              { value: 'system', label: 'System' },
            ]}
          />
        </Card.Content>
      </AppCard>

      <AppCard>
        <Card.Content style={styles.section}>
          <Text variant="titleMedium">Security & Password</Text>
          <AppTextInput
            label="Current Password"
            secureTextEntry
            value={currentPassword}
            onChangeText={setCurrentPassword}
          />
          <AppTextInput
            label="New Password (min 8 chars)"
            secureTextEntry
            value={newPassword}
            onChangeText={setNewPassword}
          />
          <AppTextInput
            label="Confirm New Password"
            secureTextEntry
            value={confirmNewPassword}
            onChangeText={setConfirmNewPassword}
          />
          <AppButton
            mode="outlined"
            loading={changingPassword}
            disabled={changingPassword}
            onPress={() => void handleChangePassword()}
          >
            Update Password
          </AppButton>
        </Card.Content>
      </AppCard>

      <AppCard>
        <Card.Content style={styles.consentRow}>
          <View style={styles.flex}>
            <Text variant="titleMedium">External AI Consent</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              Control whether documents or audio transcripts can be sent to external AI APIs.
            </Text>
          </View>
          <Switch
            accessibilityLabel="Toggle external AI processing consent"
            value={profile.ai_processing_consent}
            onValueChange={(val) => void handleConsentToggle(val)}
          />
        </Card.Content>
      </AppCard>

      <View style={styles.actions}>
        <AppButton mode="outlined" onPress={() => router.push('/modules/privacy' as Href)}>
          Privacy & Data Controls
        </AppButton>
        <AppButton
          mode="outlined"
          onPress={async () => {
            await signOut();
            router.replace('/(auth)/welcome');
          }}
        >
          Sign Out
        </AppButton>
        <AppButton
          mode="outlined"
          textColor={theme.colors.error}
          loading={deleting}
          disabled={deleting}
          onPress={openDeleteConfirmation}
        >
          Delete Account
        </AppButton>
      </View>

      <Portal>
        <Modal
          visible={reauthVisible}
          onDismiss={() => setReauthVisible(false)}
          contentContainerStyle={[
            styles.modalBox,
            { backgroundColor: theme.colors.surface },
          ]}
        >
          <Text variant="titleMedium" style={styles.bold}>
            Confirm Account Deletion
          </Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            This permanently deletes your profile, resumes, audio recordings, and progress data.
            Re-enter your password to continue.
          </Text>
          <AppTextInput
            label="Password"
            secureTextEntry
            value={reauthPassword}
            onChangeText={setReauthPassword}
          />
          <View style={styles.modalActions}>
            <AppButton mode="outlined" style={styles.flex} onPress={() => setReauthVisible(false)}>
              Cancel
            </AppButton>
            <AppButton
              buttonColor={theme.colors.error}
              style={styles.flex}
              loading={deleting}
              disabled={deleting}
              onPress={() => void handleConfirmDeleteAccount()}
            >
              Confirm Delete
            </AppButton>
          </View>
        </Modal>
      </Portal>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    gap: spacing.xs,
  },
  bold: {
    fontWeight: '700',
  },
  section: {
    gap: spacing.sm,
  },
  consentRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  flex: {
    flex: 1,
    gap: spacing.xs,
  },
  actions: {
    gap: spacing.sm,
    marginBottom: spacing.lg,
  },
  modalBox: {
    margin: spacing.lg,
    padding: spacing.lg,
    borderRadius: 16,
    gap: spacing.md,
  },
  modalActions: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
});
