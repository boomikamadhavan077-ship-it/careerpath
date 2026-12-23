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

interface RegisterForm {
  fullName: string;
  email: string;
  password: string;
  confirmPassword: string;
}

export default function RegisterScreen() {
  const theme = useTheme();
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const {
    control,
    watch,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    defaultValues: { fullName: '', email: '', password: '', confirmPassword: '' },
  });

  const passwordValue = watch('password');

  const onSubmit = async (values: RegisterForm) => {
    setServerError(null);
    setSuccessMessage(null);
    setSubmitting(true);
    try {
      const { data, error } = await supabase.auth.signUp({
        email: values.email.trim(),
        password: values.password,
        options: {
          emailRedirectTo: 'careerpath://login',
          data: { full_name: values.fullName.trim() },
        },
      });
      if (error) {
        setServerError(error.message);
        return;
      }
      if (data.session) {
        router.replace('/(auth)/onboarding');
      } else {
        setSuccessMessage(
          'Account created. Check your inbox to verify your email, then sign in.',
        );
      }
    } catch {
      setServerError('Registration failed. Please verify your network and Supabase config.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.title}>
          Create Account
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Start your personalised placement preparation journey.
        </Text>
      </View>

      {serverError ? <ErrorState message={serverError} /> : null}
      {successMessage ? <SuccessBanner message={successMessage} /> : null}

      <View style={styles.form}>
        <Controller
          control={control}
          name="fullName"
          rules={{
            required: 'Full name is required',
            minLength: { value: 2, message: 'Enter at least 2 characters' },
          }}
          render={({ field: { onChange, onBlur, value } }) => (
            <AppTextInput
              label="Full Name"
              value={value}
              onBlur={onBlur}
              onChangeText={onChange}
              errorMessage={errors.fullName?.message}
            />
          )}
        />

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

        <Controller
          control={control}
          name="password"
          rules={{
            required: 'Password is required',
            minLength: { value: 8, message: 'Use at least 8 characters' },
          }}
          render={({ field: { onChange, onBlur, value } }) => (
            <AppTextInput
              label="Password"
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
            required: 'Please confirm your password',
            validate: (val) => val === passwordValue || 'Passwords do not match',
          }}
          render={({ field: { onChange, onBlur, value } }) => (
            <AppTextInput
              label="Confirm Password"
              secureTextEntry
              value={value}
              onBlur={onBlur}
              onChangeText={onChange}
              errorMessage={errors.confirmPassword?.message}
            />
          )}
        />

        <AppButton loading={submitting} disabled={submitting} onPress={() => void handleSubmit(onSubmit)()}>
          Create Account
        </AppButton>

        <Button mode="text" onPress={() => router.replace('/(auth)/login')}>
          Already have an account? Sign In
        </Button>
      </View>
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
  form: {
    gap: spacing.sm,
  },
});
