import { MD3DarkTheme, MD3LightTheme, MD3Theme } from 'react-native-paper';

export const spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 16,
} as const;

export const lightTheme: MD3Theme = {
  ...MD3LightTheme,
  colors: {
    ...MD3LightTheme.colors,
    primary: '#1E40AF',
    onPrimary: '#FFFFFF',
    primaryContainer: '#DBEAFE',
    onPrimaryContainer: '#1E3A8A',
    secondary: '#0F766E',
    onSecondary: '#FFFFFF',
    secondaryContainer: '#CCFBF1',
    onSecondaryContainer: '#134E4A',
    background: '#F8FAFC',
    surface: '#FFFFFF',
    surfaceVariant: '#F1F5F9',
    onSurface: '#0F172A',
    onSurfaceVariant: '#475569',
    outline: '#CBD5E1',
    error: '#B91C1C',
    errorContainer: '#FEE2E2',
  },
};

export const darkTheme: MD3Theme = {
  ...MD3DarkTheme,
  colors: {
    ...MD3DarkTheme.colors,
    primary: '#60A5FA',
    onPrimary: '#0F172A',
    primaryContainer: '#1E3A8A',
    onPrimaryContainer: '#DBEAFE',
    secondary: '#2DD4BF',
    onSecondary: '#0F172A',
    secondaryContainer: '#134E4A',
    onSecondaryContainer: '#CCFBF1',
    background: '#0B1120',
    surface: '#111827',
    surfaceVariant: '#1E293B',
    onSurface: '#F8FAFC',
    onSurfaceVariant: '#94A3B8',
    outline: '#334155',
    error: '#F87171',
    errorContainer: '#7F1D1D',
  },
};
