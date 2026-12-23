import React from 'react';
import { StyleSheet } from 'react-native';
import { Text, useTheme } from 'react-native-paper';
import { radius, spacing } from '../../constants/theme';

export function CodeBlock({ children }: { children: string }) {
  const theme = useTheme();
  return (
    <Text
      variant="bodySmall"
      selectable
      style={[
        styles.codeBox,
        {
          backgroundColor: theme.colors.surfaceVariant,
          color: theme.colors.onSurface,
        },
      ]}
    >
      {children}
    </Text>
  );
}

const styles = StyleSheet.create({
  codeBox: {
    fontFamily: 'monospace',
    padding: spacing.sm,
    borderRadius: radius.sm,
  },
});
