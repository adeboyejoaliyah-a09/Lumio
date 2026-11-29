export interface StudentProfile {
  id: string;
  email: string;
  full_name: string;
  education_level: string;
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
}

export interface LearningPath {
  id: string;
  title: string;
  description: string | null;
  level: string;
  concept_count: number;
  question_count: number;
  answered_count: number;
  correct_count: number;
}

export interface LearningQuestion {
  id: string;
  prompt: string;
  question_type: string;
  options: unknown;
  expected_response_time_sec: number | null;
  difficulty_level: number | null;
  concept_title: string;
}

export interface AssessmentFeedback {
  id: string;
  question_id: string;
  is_correct: boolean;
  explanation: string | null;
  session_complete: boolean;
}

interface RequestOptions extends RequestInit {
  token?: string;
}

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
).replace(/\/+$/, '');
const LOCAL_TOKEN_KEY = 'lumio_access_token';
const SESSION_TOKEN_KEY = 'lumio_session_token';

export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return (
    window.localStorage.getItem(LOCAL_TOKEN_KEY) ||
    window.sessionStorage.getItem(SESSION_TOKEN_KEY)
  );
}

export function storeAuthToken(token: string, remember: boolean): void {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(LOCAL_TOKEN_KEY);
  window.sessionStorage.removeItem(SESSION_TOKEN_KEY);
  window[remember ? 'localStorage' : 'sessionStorage'].setItem(
    remember ? LOCAL_TOKEN_KEY : SESSION_TOKEN_KEY,
    token,
  );
}

export function clearAuthToken(): void {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(LOCAL_TOKEN_KEY);
  window.sessionStorage.removeItem(SESSION_TOKEN_KEY);
}

async function request<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { token, headers: requestHeaders, ...init } = options;
  const headers = new Headers(requestHeaders);
  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const authToken = token || getAuthToken();
  if (authToken) headers.set('Authorization', `Bearer ${authToken}`);

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(', ')
      : detail;
    throw new Error(
      typeof message === 'string'
        ? message
        : `Request failed with status ${response.status}`,
    );
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  register: (data: {
    email: string;
    password: string;
    full_name: string;
  }) =>
    request<StudentProfile>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  login: (email: string, password: string) =>
    request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  getCurrentUser: (token?: string) =>
    request<StudentProfile>('/auth/me', { token }),

  getProfile: () => request<StudentProfile>('/students/me'),

  updateProfile: (data: Partial<Pick<StudentProfile, 'full_name' | 'education_level'>>) =>
    request<StudentProfile>('/students/me', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  getLearningPaths: () => request<LearningPath[]>('/learning/paths'),

  createLearningSession: (topicId: string) =>
    request<{ id: string; topic_id: string; status: string }>('/learning/sessions', {
      method: 'POST',
      body: JSON.stringify({ topic_id: topicId, session_type: 'practice' }),
    }),

  getNextQuestion: (sessionId: string) =>
    request<LearningQuestion>(
      `/learning/sessions/${encodeURIComponent(sessionId)}/questions/next`,
    ),

  submitAnswer: (
    sessionId: string,
    data: { question_id: string; response: string; response_time_ms: number },
  ) =>
    request<AssessmentFeedback>(
      `/learning/sessions/${encodeURIComponent(sessionId)}/attempts`,
      { method: 'POST', body: JSON.stringify(data) },
    ),
};
