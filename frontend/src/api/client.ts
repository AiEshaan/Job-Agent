const API_BASE = import.meta.env.VITE_API_URL || '/api';

function getToken(): string {
  return localStorage.getItem('auth_token') || '';
}

function setToken(token: string) {
  localStorage.setItem('auth_token', token);
}

function clearToken() {
  localStorage.removeItem('auth_token');
}

function isAuthenticated(): boolean {
  return !!getToken();
}

async function fetchApi<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = { 'Content-Type': 'application/json', ...options?.headers as Record<string, string> };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  });
  if (res.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new Error('Session expired. Please log in again.');
  }
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || `HTTP ${res.status}`);
  }
  return res.json();
}

export interface Stats {
  total_contacts: number;
  total_emails_sent: number;
  total_jobs_found: number;
  total_applications: number;
  recent_activity: { type: string; title: string; company: string; date: string }[];
}

export interface Job {
  id: number;
  title: string;
  company: string;
  url: string;
  location?: string;
  source?: string;
  fit_score: number;
  found_at?: string;
}

export interface Contact {
  id: number;
  name: string;
  email: string;
  company?: string;
  title?: string;
  source: string;
  created_at?: string;
}

export interface Application {
  id: number;
  job_id: number;
  job_title?: string;
  company?: string;
  status: string;
  applied_at?: string;
  ats_score?: number;
  notes?: string;
}

export interface FollowUpDraft {
  to: string;
  subject: string;
  body: string;
  approved?: boolean;
}

export interface FollowUpRun {
  run_id: string;
  status: string;
  message?: string;
  drafts?: FollowUpDraft[];
}

export interface GraphRun {
  run_id: string;
  status: string;
  state?: Record<string, unknown>;
  error?: string;
}

export interface ATSScoreResult {
  score: number;
  missing_keywords: string[];
  keyword_match_details: Record<string, string>;
  suggestions: string[];
}

export interface Profile {
  name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  target_roles: string[];
  target_locations: string[];
  summary: string;
  skills: string[];
  experience: { company: string; title: string; start: string; end: string; bullets: string[] }[];
  education: { school: string; degree: string; year: string }[];
  projects: { name: string; description: string; link: string }[];
  resume_text: string;
  has_resume_file: boolean;
}

export interface ResumeParseResult {
  name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  summary: string;
  skills: string[];
  target_roles: string[];
  target_locations: string[];
  experience: { company: string; title: string; start: string; end: string; bullets: string[] }[];
  education: { school: string; degree: string; year: string }[];
  projects: { name: string; description: string; link: string }[];
}

export interface SettingsData {
  settings: Record<string, string>;
}

export interface UploadResumeResult {
  filename: string;
  size: number;
  resume_text: string;
  parsed: ResumeParseResult;
  auto_filled: boolean;
  fields_filled: string[];
  message: string;
}

export const api = {
  health: () => fetchApi<{ status: string }>('/health'),
  stats: () => fetchApi<Stats>('/stats/dashboard'),

  jobs: (params?: { min_fit?: number; company?: string; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.min_fit) q.set('min_fit', String(params.min_fit));
    if (params?.company) q.set('company', params.company);
    if (params?.offset) q.set('offset', String(params.offset));
    return fetchApi<{ jobs: Job[]; total: number }>(`/jobs?${q}`);
  },
  scrapeJobs: (companies: string[]) =>
    fetchApi<{ results: Record<string, { jobs_found: number }> }>('/jobs/scrape', {
      method: 'POST',
      body: JSON.stringify({ companies }),
    }),
  deleteJob: (id: number) =>
    fetchApi<{ message: string }>(`/jobs/${id}`, { method: 'DELETE' }),
  jobDiscovery: (companies: string[], platforms: string[] = ['greenhouse', 'lever']) =>
    fetchApi<{ run_id: string; jobs_found: number }>('/agents/job-discovery', {
      method: 'POST',
      body: JSON.stringify({ companies, platforms }),
    }),

  contacts: () => fetchApi<{ contacts: Contact[]; total: number }>('/contacts'),
  createContact: (c: Partial<Contact>) =>
    fetchApi<Contact>('/contacts', { method: 'POST', body: JSON.stringify(c) }),
  updateContact: (id: number, data: Partial<Contact>) =>
    fetchApi<Contact>(`/contacts/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteContact: (id: number) =>
    fetchApi<{ message: string }>(`/contacts/${id}`, { method: 'DELETE' }),

  applications: (status?: string) => {
    const q = status ? `?status=${status}` : '';
    return fetchApi<{ applications: Application[]; total: number }>(`/applications${q}`);
  },
  createApplication: (jobId: number) =>
    fetchApi<Application>('/applications', {
      method: 'POST',
      body: JSON.stringify({ job_id: jobId }),
    }),
  updateApplication: (id: number, data: Partial<Application>) =>
    fetchApi<Application>(`/applications/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  atsScore: (jd: string, resume: string) =>
    fetchApi<ATSScoreResult>('/agents/ats-score', {
      method: 'POST',
      body: JSON.stringify({ job_description: jd, resume_text: resume }),
    }),

  coverLetter: (jobTitle: string, company: string, jd: string, companyResearch?: string, tone?: string) =>
    fetchApi<{ cover_letter: string }>('/agents/cover-letter', {
      method: 'POST',
      body: JSON.stringify({ job_title: jobTitle, company, job_description: jd, company_research: companyResearch || '', tone: tone || 'professional' }),
    }),

  coldEmail: (name: string, company: string) =>
    fetchApi<{ email_body: string }>('/agents/cold-email', {
      method: 'POST',
      body: JSON.stringify({ recruiter_name: name, company }),
    }),

  followUpStart: (daysThreshold: number = 7) =>
    fetchApi<FollowUpRun>('/agents/follow-up/start', {
      method: 'POST',
      body: JSON.stringify({ days_threshold: daysThreshold }),
    }),

  followUpApprove: (runId: string, approved: boolean) =>
    fetchApi<FollowUpRun>('/agents/follow-up/approve', {
      method: 'POST',
      body: JSON.stringify({ run_id: runId, approved }),
    }),

  followUpApproveAll: (runId: string, approved: boolean) =>
    fetchApi<FollowUpRun>('/agents/follow-up/approve-all', {
      method: 'POST',
      body: JSON.stringify({ run_id: runId, approved }),
    }),

  followUpStatus: (runId: string) =>
    fetchApi<FollowUpRun>(`/agents/follow-up/status/${runId}`),

  coldEmailGraphStart: (name: string, company: string, domain: string, title?: string, customMessage?: string, contactEmail?: string) =>
    fetchApi<GraphRun>('/agents/cold-email-graph', {
      method: 'POST',
      body: JSON.stringify({ name, company, domain, title: title || '', custom_message: customMessage || '', contact_email: contactEmail || '' }),
    }),

  coldEmailGraphApprove: (runId: string, approved: boolean) =>
    fetchApi<GraphRun>('/agents/cold-email-graph/approve', {
      method: 'POST',
      body: JSON.stringify({ run_id: runId, approved }),
    }),

  coldEmailGraphStatus: (runId: string) =>
    fetchApi<GraphRun>(`/agents/cold-email-graph/status/${runId}`),

  autoApplyGraphStart: (minFitScore: number = 0.7) =>
    fetchApi<GraphRun>('/agents/auto-apply-graph', {
      method: 'POST',
      body: JSON.stringify({ min_fit_score: minFitScore }),
    }),

  autoApplyGraphApprove: (runId: string, approved: boolean) =>
    fetchApi<GraphRun>('/agents/auto-apply-graph/approve', {
      method: 'POST',
      body: JSON.stringify({ run_id: runId, approved }),
    }),

  autoApplyGraphStatus: (runId: string) =>
    fetchApi<GraphRun>(`/agents/auto-apply-graph/status/${runId}`),

  listRuns: () =>
    fetchApi<{ runs: { run_id: string; graph_name: string; status: string; started_at?: string; completed_at?: string }[] }>('/agents/runs'),

  emailHistory: (params?: { status?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set('status', params.status);
    if (params?.limit) q.set('limit', String(params.limit));
    if (params?.offset) q.set('offset', String(params.offset));
    return fetchApi<{ emails: { id: number; contact_name: string; contact_email: string; company?: string; subject: string; body?: string; status: string; sent_at?: string; follow_up_count: number }[]; total: number }>(`/emails/history?${q}`);
  },

  findRecruiters: (company: string, domain: string, titleHints?: string[]) =>
    fetchApi<{ recruiters: { company: string; name: string; email: string; title: string; source: string }[]; total: number }>('/agents/find-recruiters', {
      method: 'POST',
      body: JSON.stringify({ company, domain, title_hints: titleHints || null }),
    }),

  getProfile: () => fetchApi<Profile>('/profile'),

  initProfile: () => fetchApi<Profile>('/profile/init', { method: 'POST' }),

  updateProfile: (data: Partial<Profile>) =>
    fetchApi<Profile>('/profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  uploadResume: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 120_000);
    try {
      const res = await fetch(`${API_BASE}/profile/resume`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });
      if (!res.ok) {
        const err = await res.text();
        throw new Error(err || `HTTP ${res.status}`);
      }
      return res.json() as Promise<UploadResumeResult>;
    } catch (err: any) {
      if (err.name === 'AbortError') {
        throw new Error('Resume parsing timed out. The server may still be processing — check your profile in a moment.');
      }
      throw err;
    } finally {
      clearTimeout(timeoutId);
    }
  },

  getResumeStatus: () => fetchApi<{ uploaded: boolean; has_text: boolean; filename: string | null; text_length: number }>('/profile/resume'),

  getSettings: () => fetchApi<SettingsData>('/settings'),

  updateSettings: (settings: Record<string, string>) =>
    fetchApi<{ message: string; settings: Record<string, string> }>('/settings', {
      method: 'PUT',
      body: JSON.stringify({ settings }),
    }),

  register: (email: string, password: string) =>
    fetchApi<{ message: string; token?: string; user?: { email: string; verify_url: string } }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  login: (email: string, password: string) =>
    fetchApi<{ message: string; token: string; user: { id: number; email: string } }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  getMe: () => fetchApi<{ id: number; email: string; is_verified: number }>('/auth/me'),

  changePassword: (currentPassword: string, newPassword: string) =>
    fetchApi<{ message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    }),
};

export { getToken, setToken, clearToken, isAuthenticated };

let _queryClientRef: any = null;
export function setQueryClient(qc: any) { _queryClientRef = qc; }
export function logout() {
  clearToken();
  _queryClientRef?.clear();
  window.location.href = '/login';
}