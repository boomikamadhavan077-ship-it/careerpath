import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Session, User } from '@supabase/supabase-js';
import { ApiError } from '../services/apiClient';
import { profileService } from '../services/profile.service';
import { isSupabaseConfigured, supabase } from '../services/supabase';
import { UserProfile } from '../types/profile';
import { useAppTheme } from './ThemeContext';

interface AuthContextValue {
  session: Session | null;
  user: User | null;
  profile: UserProfile | null;
  loading: boolean;
  profileError: string | null;
  refreshProfile: () => Promise<UserProfile | null>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { setThemePreference } = useAppTheme();
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [profileError, setProfileError] = useState<string | null>(null);

  const loadProfile = useCallback(async (): Promise<UserProfile | null> => {
    setProfileError(null);
    try {
      const data = await profileService.getProfile();
      setProfile(data);
      if (data.preferences?.theme_preference) {
        setThemePreference(data.preferences.theme_preference);
      }
      return data;
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        // User is authenticated but has not completed onboarding yet
        setProfile(null);
        return null;
      }
      setProfileError(err instanceof Error ? err.message : 'Could not load user profile.');
      return null;
    }
  }, [setThemePreference]);

  useEffect(() => {
    let mounted = true;

    async function initAuth() {
      if (!isSupabaseConfigured) {
        if (mounted) setLoading(false);
        return;
      }
      try {
        const { data } = await supabase.auth.getSession();
        if (!mounted) return;
        setSession(data.session);
        if (data.session) {
          await loadProfile();
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }

    initAuth();

    const { data: authListener } = supabase.auth.onAuthStateChange(async (_event, newSession) => {
      if (!mounted) return;
      setSession(newSession);
      if (newSession) {
        setLoading(true);
        try {
          await loadProfile();
        } finally {
          if (mounted) setLoading(false);
        }
      } else {
        setProfile(null);
        setProfileError(null);
        setLoading(false);
      }
    });

    return () => {
      mounted = false;
      authListener.subscription.unsubscribe();
    };
  }, [loadProfile]);

  const signOut = useCallback(async () => {
    await supabase.auth.signOut();
    setSession(null);
    setProfile(null);
  }, []);

  const value = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      profile,
      loading,
      profileError,
      refreshProfile: loadProfile,
      signOut,
    }),
    [session, profile, loading, profileError, loadProfile, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
