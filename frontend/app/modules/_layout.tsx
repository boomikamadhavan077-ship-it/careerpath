import React from 'react';
import { Stack } from 'expo-router';
import { useTheme } from 'react-native-paper';

export default function ModulesLayout() {
  const theme = useTheme();
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: theme.colors.surface },
        headerTintColor: theme.colors.onSurface,
        headerShadowVisible: false,
      }}
    >
      <Stack.Screen name="resume" options={{ title: 'AI Resume Analyser' }} />
      <Stack.Screen name="linkedin" options={{ title: 'LinkedIn Improvement' }} />
      <Stack.Screen name="interview" options={{ title: 'Interview Preparation' }} />
      <Stack.Screen name="communication" options={{ title: '30-Day Communication' }} />
      <Stack.Screen name="gd" options={{ title: 'Group Discussion Practice' }} />
      <Stack.Screen name="aptitude" options={{ title: 'Aptitude Preparation' }} />
      <Stack.Screen name="programming" options={{ title: 'Programming & Coding' }} />
      <Stack.Screen name="dsa" options={{ title: 'DSA 2D Visual Learning' }} />
      <Stack.Screen name="privacy" options={{ title: 'Privacy & Data Controls' }} />
    </Stack>
  );
}
