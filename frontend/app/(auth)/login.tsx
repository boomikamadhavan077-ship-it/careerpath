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
} from '../../src/components/common';
import { spacing } from '../../src/constants/theme';
import { supabase } from '../../src/services/supabase';

interface LoginForm {
  email: string;
  password: string;
}

export default function LoginScreen() {
  const theme = useTheme();
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    defaultValues: { email: '', password: '' },
  });

  const onSubmit = async (values: LoginForm) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const { error } = await supabase.auth.signInWithPassword({
        email: values.email.trim(),
        password: values.password,
      });
      if (error) {
        setServerError(error.message);
        return;
      }
      router.replace('/');
    } catch {
      setServerError('Unable to sign in right now. Please check your internet connection.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.title}>
          Welcome back
        </Text>
        <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
          Sign in to continue your placement preparation.
        </Text>
      </View>

      {serverError ? <ErrorState message={serverError} /> : null}

      <View style={styles.form}>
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
            minLength: { value: 6, message: 'Password must be at least 6 characters' },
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

        <Button
          mode="text"
          onPress={() => router.push('/(auth)/forgot-password')}
          style={styles.forgotBtn}
        >
          Forgot password?
        </Button>

        <AppButton loading={submitting} disabled={submitting} onPress={() => void handleSubmit(onSubmit)()}>
          Sign In
        </AppButton>

        <Button mode="text" onPress={() => router.replace('/(auth)/register')}>
          New to CareerPath? Create an account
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
  forgotBtn: {
    alignSelf: 'flex-end',
  },
});
