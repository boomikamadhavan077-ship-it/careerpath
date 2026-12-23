import React from 'react';
import { StyleProp, StyleSheet, ViewStyle } from 'react-native';
import { Button, ButtonProps, Card, HelperText, TextInput, TextInputProps, useTheme } from 'react-native-paper';
import { radius, spacing } from '../../constants/theme';

export function AppButton({ style, contentStyle, ...props }: ButtonProps) {
  return (
    <Button
      mode="contained"
      accessibilityRole="button"
      {...props}
      style={[styles.button, style]}
      contentStyle={[styles.buttonContent, contentStyle]}
    />
  );
}

interface AppCardProps {
  children: React.ReactNode;
  style?: StyleProp<ViewStyle>;
  onPress?: () => void;
}

export function AppCard({ style, children, onPress }: AppCardProps) {
  const theme = useTheme();
  return (
    <Card
      mode="elevated"
      onPress={onPress}
      style={[styles.card, { backgroundColor: theme.colors.surface }, style]}
    >
      {children}
    </Card>
  );
}

interface AppTextInputProps extends TextInputProps {
  errorMessage?: string;
}

export function AppTextInput({ errorMessage, style, ...props }: AppTextInputProps) {
  return (
    <>
      <TextInput
        mode="outlined"
        error={Boolean(errorMessage)}
        style={[styles.input, style]}
        {...props}
      />
      {errorMessage ? (
        <HelperText type="error" visible padding="none" style={styles.helper}>
          {errorMessage}
        </HelperText>
      ) : null}
    </>
  );
}

const styles = StyleSheet.create({
  button: {
    borderRadius: radius.md,
  },
  buttonContent: {
    paddingVertical: spacing.xs,
    minHeight: 44,
  },
  card: {
    borderRadius: radius.lg,
  },
  input: {
    backgroundColor: 'transparent',
  },
  helper: {
    marginTop: -4,
    marginBottom: spacing.xs,
  },
});
