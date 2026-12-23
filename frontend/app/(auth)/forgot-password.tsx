import React, { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { Button, Text, useTheme } from 'react-native-paper';
import {
  AppButton,
  AppTextInput,
  ErrorState,
  ScreenContainer,
  SuccessBanner,
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { supabase } from '../../src/services/supabase';

interface ForgotForm {
  email: string;
}

export default function ForgotPasswordScreen() {
  const theme = useTheme();
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotForm>({ defaultValues: { email: '' } });

  const onSubmit = async (values: ForgotForm) => {
    setErrorMessage(null);
    setSuccessMessage(null);
    setSubmitting(true);
    try {
      const { error } = await supabase.auth.resetPasswordForEmail(values.email.trim(), {
        redirectTo: 'careerpath://reset-password',
      });
      if (error) {
        setErrorMessage(error.message);
        return;
      }
      setSuccessMessage('Password reset instructions sent. Check your email inbox.');
    } catch {
      setErrorMessage('Could not send password reset email.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.title}>
          Forgot Password
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Enter your registered email to receive a reset link.
        </Text>
      </View>

      {errorMessage ? <ErrorState message={errorMessage} /> : null}
      {successMessage ? <SuccessBanner message={successMessage} /> : null}

      <Controller
        control={control}
        name="email"
        rules={{
          required: 'Email is required',
          pattern: { value: /\S+@\S+\.\S+/, message: 'Enter a valid email address' },
        }}
        render={({ field: { onChange, onBlur, value } }) => (
          <AppTextInput
            label="Email"
            autoCapitalize="none"
            keyboardType="email-address"
            value={value}
            onBlur={onBlur}
            onChangeText={onChange}
            errorMessage={errors.email?.message}
          />
        )}
      />

      <AppButton loading={submitting} disabled={submitting} onPress={() => void handleSubmit(onSubmit)()}>
        Send Reset Link
      </AppButton>

      <Button mode="text" onPress={() => router.back()}>
        Back to Sign In
      </Button>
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
