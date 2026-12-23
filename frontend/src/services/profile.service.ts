import { apiRequest } from './apiClient';
import { OnboardingPayload, ProfileUpdatePayload, UserProfile } from '../types/profile';

export const profileService = {
  getProfile: (): Promise<UserProfile> => apiRequest<UserProfile>('/profile'),

  completeOnboarding: (payload: OnboardingPayload): Promise<UserProfile> =>
    apiRequest<UserProfile>('/profile/onboarding', {
      method: 'POST',
      body: payload,
    }),

  updateProfile: (payload: ProfileUpdatePayload): Promise<UserProfile> =>
    apiRequest<UserProfile>('/profile', {
      method: 'PATCH',
      body: payload,
    }),

  updateConsent: (ai_processing_consent: boolean): Promise<{
    ai_processing_consent: boolean;
    consent_updated_at: string | null;
  }> =>
    apiRequest('/profile/consent', {
      method: 'PATCH',
      body: { ai_processing_consent },
    }),

  deleteAccount: (): Promise<{ message: string }> =>
    apiRequest<{ message: string }>('/auth/account', {
      method: 'DELETE',
    }),
};
