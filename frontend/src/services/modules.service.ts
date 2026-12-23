import { Platform } from 'react-native';
import { apiRequest, apiUpload } from './apiClient';
import {
  AptitudeCategory,
  AptitudeQuestion,
  AptitudeSubmitResult,
  AptitudeTopic,
  CodingProblemItem,
  CodingSubmissionItem,
  DashboardSummary,
  DSATopicItem,
  GDTopicItem,
  InterviewAttemptItem,
  InterviewQuestionItem,
  LearningModuleItem,
  LinkedInContentItem,
  LinkedInProfileData,
  ProgrammingLanguageItem,
  ResumeAnalysis,
  ResumeFile,
  SpeakingAttemptItem,
  SpeakingChallengeDay,
} from '../types/modules';

function appendPickedFile(
  form: FormData,
  fileUri: string,
  fileName: string,
  mimeType: string,
  webFile?: File,
) {
  if (Platform.OS === 'web' && webFile) {
    form.append('file', webFile, fileName);
    return;
  }
  form.append('file', { uri: fileUri, name: fileName, type: mimeType } as unknown as Blob);
}

export const resumeService = {
  upload: (fileUri: string, fileName: string, mimeType: string, webFile?: File) => {
    const form = new FormData();
    appendPickedFile(form, fileUri, fileName, mimeType, webFile);
    return apiUpload<ResumeFile>('/resume/upload', form);
  },
  listFiles: () => apiRequest<ResumeFile[]>('/resume/files'),
  analyse: (payload: {
    resume_id: string;
    job_title: string;
    company?: string;
    job_description_text: string;
  }) => apiRequest<ResumeAnalysis>('/resume/analyse', { method: 'POST', body: payload }),
  listAnalyses: () => apiRequest<ResumeAnalysis[]>('/resume/analyses'),
  updateDraft: (id: string, improved_draft_text: string) =>
    apiRequest<ResumeAnalysis>(`/resume/analyses/${id}/draft`, {
      method: 'PATCH',
      body: { improved_draft_text },
    }),
  deleteResume: (id: string) => apiRequest<{ message: string }>(`/resume/${id}`, { method: 'DELETE' }),
};

export const linkedinService = {
  getProfile: () => apiRequest<LinkedInProfileData>('/linkedin/profile'),
  saveProfile: (payload: {
    headline: string;
    about_text: string;
    skills: string[];
    projects: string[];
    experiences: string[];
  }) => apiRequest<LinkedInProfileData>('/linkedin/profile', { method: 'POST', body: payload }),
  generate: (payload: {
    content_type: 'headline' | 'about' | 'project' | 'experience' | 'post_project' | 'post_achievement';
    context_input: string;
    target_role?: string;
    scheduled_date?: string;
  }) => apiRequest<LinkedInContentItem>('/linkedin/generate', { method: 'POST', body: payload }),
  listContent: () => apiRequest<LinkedInContentItem[]>('/linkedin/content'),
  updateContent: (
    id: string,
    payload: { edited_text?: string; scheduled_date?: string; status?: 'draft' | 'scheduled' | 'published' },
  ) => apiRequest<LinkedInContentItem>(`/linkedin/content/${id}`, { method: 'PATCH', body: payload }),
  deleteContent: (id: string) =>
    apiRequest<{ message: string }>(`/linkedin/content/${id}`, { method: 'DELETE' }),
};

export const interviewService = {
  listQuestions: (category?: string, role?: string) => {
    const params = new URLSearchParams();
    if (category) params.set('category', category);
    if (role) params.set('role', role);
    const qs = params.toString();
    return apiRequest<InterviewQuestionItem[]>(`/interview/questions${qs ? `?${qs}` : ''}`);
  },
  startMock: (payload: {
    role: string;
    category: string;
    difficulty: 'Beginner' | 'Intermediate' | 'Advanced';
  }) =>
    apiRequest<{ id: string; role: string; category: string; difficulty: string }>('/interview/mock', {
      method: 'POST',
      body: payload,
    }),
  submitMockAnswer: (
    mockId: string,
    payload: { question_id?: string; question_prompt: string; user_answer: string },
  ) =>
    apiRequest<InterviewAttemptItem>(`/interview/mock/${mockId}/answer`, {
      method: 'POST',
      body: payload,
    }),
  submitProjectPractice: (payload: {
    custom_project_title?: string;
    question_prompt: string;
    user_answer: string;
  }) => apiRequest<InterviewAttemptItem>('/interview/project-practice', { method: 'POST', body: payload }),
  listHistory: () => apiRequest<InterviewAttemptItem[]>('/interview/history'),
};

export const communicationService = {
  get30DayChallenge: () => apiRequest<SpeakingChallengeDay[]>('/communication/challenge'),
  uploadAttempt: (payload: {
    dayNumber: number;
    mediaType: 'audio' | 'video';
    durationSeconds: number;
    fileUri: string;
    fileName: string;
    mimeType: string;
    webFile?: File;
    transcriptOverride?: string;
  }) => {
    const form = new FormData();
    form.append('day_number', String(payload.dayNumber));
    form.append('media_type', payload.mediaType);
    form.append('duration_seconds', String(payload.durationSeconds));
    if (payload.transcriptOverride) {
      form.append('transcript_override', payload.transcriptOverride);
    }
    appendPickedFile(form, payload.fileUri, payload.fileName, payload.mimeType, payload.webFile);
    return apiUpload<SpeakingAttemptItem>('/communication/attempts', form);
  },
  listAttempts: (dayNumber?: number) =>
    apiRequest<SpeakingAttemptItem[]>(
      `/communication/attempts${dayNumber ? `?day_number=${dayNumber}` : ''}`,
    ),
  getAttempt: (id: string) => apiRequest<SpeakingAttemptItem>(`/communication/attempts/${id}`),
  getMediaUrl: (id: string) =>
    apiRequest<{ signed_url: string | null; expires_in_seconds: number }>(
      `/communication/attempts/${id}/media-url`,
    ),
  deleteAttempt: (id: string) =>
    apiRequest<{ message: string }>(`/communication/attempts/${id}`, { method: 'DELETE' }),
};

export const gdService = {
  listTopics: (category?: string) =>
    apiRequest<GDTopicItem[]>(`/gd/topics${category ? `?category=${encodeURIComponent(category)}` : ''}`),
  submitAttempt: (payload: {
    topic_id: string;
    stance: 'For' | 'Against' | 'Balanced';
    duration_seconds: number;
    self_eval_checklist: Record<string, boolean>;
    notes: string;
  }) => apiRequest('/gd/attempts', { method: 'POST', body: payload }),
};

export const aptitudeService = {
  listCategories: () => apiRequest<AptitudeCategory[]>('/aptitude/categories'),
  listTopics: (categoryId?: string) =>
    apiRequest<AptitudeTopic[]>(`/aptitude/topics${categoryId ? `?category_id=${categoryId}` : ''}`),
  listQuestions: (topicId?: string, companyTag?: string) => {
    const params = new URLSearchParams();
    if (topicId) params.set('topic_id', topicId);
    if (companyTag) params.set('company_tag', companyTag);
    const qs = params.toString();
    return apiRequest<AptitudeQuestion[]>(`/aptitude/questions${qs ? `?${qs}` : ''}`);
  },
  submitTest: (payload: {
    topic_id?: string;
    company_tag?: string;
    time_taken_seconds: number;
    answers: { question_id: string; selected_option_index: number }[];
  }) => apiRequest<AptitudeSubmitResult>('/aptitude/tests/submit', { method: 'POST', body: payload }),
  listHistory: () =>
    apiRequest<
      {
        id: string;
        topic_id: string | null;
        company_tag: string | null;
        score: number;
        total_questions: number;
        time_taken_seconds: number;
        created_at: string;
      }[]
    >('/aptitude/history'),
};

export const programmingService = {
  listLanguages: () => apiRequest<ProgrammingLanguageItem[]>('/programming/languages'),
  listModules: (languageId?: string, role?: string) => {
    const params = new URLSearchParams();
    if (languageId) params.set('language_id', languageId);
    if (role) params.set('role', role);
    const qs = params.toString();
    return apiRequest<LearningModuleItem[]>(`/programming/modules${qs ? `?${qs}` : ''}`);
  },
  completeModule: (moduleId: string) =>
    apiRequest<{ message: string }>(`/programming/modules/${moduleId}/complete`, { method: 'POST' }),
  listProblems: () => apiRequest<CodingProblemItem[]>('/programming/problems'),
  submitSolution: (payload: {
    problem_id: string;
    language: 'python' | 'cpp' | 'c' | 'java' | 'javascript';
    source_code: string;
  }) => apiRequest<CodingSubmissionItem>('/programming/submissions', { method: 'POST', body: payload }),
};

export const dsaService = {
  listTopics: () => apiRequest<DSATopicItem[]>('/dsa/topics'),
  updateProgress: (topicId: string, status: 'not_started' | 'in_progress' | 'completed', notes: string) =>
    apiRequest(`/dsa/progress/${topicId}`, { method: 'PATCH', body: { status, notes } }),
};

export const progressService = {
  getDashboard: () => apiRequest<DashboardSummary>('/progress/dashboard'),
  createGoal: (payload: { target_minutes: number; goal_title: string }) =>
    apiRequest('/progress/goals', { method: 'POST', body: payload }),
};
