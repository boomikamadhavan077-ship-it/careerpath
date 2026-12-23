import React, { useEffect, useState } from 'react';
import * as Linking from 'expo-linking';
import { Controller, useForm } from 'react-hook-form';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppTextInput,
  ErrorState,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { supabase } from '../../src/services/supabase';

interface ResetForm {
  password: string;
  confirmPassword: string;
}

export default function ResetPasswordScreen() {
  const theme = useTheme();
  const incomingUrl = Linking.useURL();
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [linkReady, setLinkReady] = useState<boolean>(false);

  const {
    control,
    watch,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetForm>({ defaultValues: { password: '', confirmPassword: '' } });

  const newPassword = watch('password');

  useEffect(() => {
    async function consumeRecoveryUrl(url: string | null) {
      if (!url) return;
      try {
        const [, hashPart] = url.split('#');
        const queryPart = url.includes('?') ? url.split('?')[1].split('#')[0] : '';
        const params = new URLSearchParams(hashPart || queryPart);
        const code = params.get('code');
        const accessToken = params.get('access_token');
        const refreshToken = params.get('refresh_token');

        if (code) {
          const { error } = await supabase.auth.exchangeCodeForSession(code);
          if (error) setErrorMessage(error.message);
          else setLinkReady(true);
        } else if (accessToken && refreshToken) {
          const { error } = await supabase.auth.setSession({
            access_token: accessToken,
            refresh_token: refreshToken,
          });
          if (error) setErrorMessage(error.message);
          else setLinkReady(true);
        }
      } catch {
        setErrorMessage('Invalid or expired password reset link.');
      }
    }

    void consumeRecoveryUrl(incomingUrl);
  }, [incomingUrl]);

  const onSubmit = async (values: ResetForm) => {
    setErrorMessage(null);
    setSuccessMessage(null);
    setSubmitting(true);
    try {
      const { data } = await supabase.auth.getSession();
      if (!data.session) {
        setErrorMessage('Open the password reset link from your email first so your recovery session is active.');
        return;
      }
      const { error } = await supabase.auth.updateUser({ password: values.password });
      if (error) {
        setErrorMessage(error.message);
        return;
      }
      setSuccessMessage('Password updated successfully.');
      setTimeout(() => router.replace('/(auth)/login'), 1000);
    } catch {
      setErrorMessage('Could not update password. Please reopen the reset link.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.title}>
          Reset Password
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Choose a strong new password for your CareerPath account.
        </Text>
      </View>

      {linkReady ? <SuccessBanner message="Recovery link verified. Enter your new password below." /> : null}
      {errorMessage ? <ErrorState message={errorMessage} /> : null}
      {successMessage ? <SuccessBanner message={successMessage} /> : null}

      <Controller
        control={control}
        name="password"
        rules={{
          required: 'New password is required',
          minLength: { value: 8, message: 'Use at least 8 characters' },
        }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="New Password"
            secureTextEntry
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.password?.message}
          />
        )}
      />

      <Controller
        control={control}
        name="confirmPassword"
        rules={{
          required: 'Confirm your password',
          validate: (val) => val === newPassword || 'Passwords do not match',
        }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Confirm New Password"
            secureTextEntry
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.confirmPassword?.message}
          />
        )}
      />

      <AppButton loading={submitting} disabled={submitting} onPress={() => void handleSubmit(onSubmit)()}>
        Update Password
      </AppButton>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  header: {
    marginTop: spacing.md,
    gap: spacing.xs,
  },
  title: {
    fontWeight: '700',
  },
});
