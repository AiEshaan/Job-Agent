import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { api } from '../api/client';
import { Loader2, CheckCircle, XCircle, Lightbulb, FileText } from 'lucide-react';

const RESUME_PREVIEW_MAX = 500;

export function ATSScorerPage() {
  const [jd, setJd] = useState('');
  const [resume, setResume] = useState('');
  const [useStored, setUseStored] = useState(true);

  const profileQuery = useQuery({
    queryKey: ['profile'],
    queryFn: async () => {
      try { return await api.getProfile(); }
      catch { return null; }
    },
  });

  const profileLoading = profileQuery.isLoading;
  const profileData = profileQuery.data;
  const hasStoredResume = !!profileData?.resume_text;

  const mutation = useMutation({
    mutationFn: () => {
      const resumeText = useStored && hasStoredResume ? '' : resume;
      return api.atsScore(jd, resumeText);
    },
  });

  const resumePreview = profileData?.resume_text || '';
  const truncatedPreview = resumePreview.length > RESUME_PREVIEW_MAX
    ? resumePreview.slice(0, RESUME_PREVIEW_MAX) + '...'
    : resumePreview;

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">ATS Scorer</h1>
      <p className="text-gray-500 mb-6">Get an ATS compatibility score for your resume against a job description.</p>

      <div className="grid grid-cols-2 gap-6 mb-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Job Description</label>
          <textarea
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            rows={12}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono"
            placeholder="Paste the job description here..."
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Your Resume</label>
          {profileLoading ? (
            <div className="flex items-center gap-2 text-sm text-gray-500 mb-2">
              <Loader2 className="w-4 h-4 animate-spin" /> Loading profile...
            </div>
          ) : hasStoredResume ? (
            <>
              <label className="flex items-center gap-2 mb-2 text-sm text-gray-600">
                <input
                  type="checkbox"
                  checked={useStored}
                  onChange={(e) => setUseStored(e.target.checked)}
                  className="rounded border-gray-300"
                />
                <FileText className="w-4 h-4 text-blue-600" />
                Use uploaded resume from Profile ({profileData?.resume_text?.length || 0} chars)
              </label>
            </>
          ) : null}

          {!useStored && (
            <textarea
              value={resume}
              onChange={(e) => setResume(e.target.value)}
              rows={12}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono"
              placeholder="Paste your resume text here..."
            />
          )}
          {useStored && hasStoredResume && (
            <div className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm bg-gray-50 max-h-48 overflow-y-auto font-mono">
              {truncatedPreview}
            </div>
          )}
          {hasStoredResume && (
            <p className="text-xs text-green-600 mt-1">Resume uploaded in Profile — will be used automatically</p>
          )}
          {!profileLoading && !hasStoredResume && (
            <p className="text-xs text-yellow-600 mt-1">No resume uploaded. Go to Profile to upload one, or paste text above.</p>
          )}
        </div>
      </div>

      <button
        onClick={() => mutation.mutate()}
        disabled={mutation.isPending || !jd || (!useStored && !resume)}
        className="px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
      >
        {mutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
        Analyze ATS Score
      </button>

      {mutation.isError && (
        <div className="mt-6 flex items-center gap-2 text-red-600 bg-red-50 rounded-lg p-4">
          <XCircle className="w-5 h-5 shrink-0" />
          <span className="text-sm">Analysis failed: {mutation.error.message}</span>
        </div>
      )}

      {mutation.data && (
        <div className="mt-8 bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-4 mb-6">
            {mutation.data.score != null ? (
              <>
                <div className={`p-3 rounded-full ${
                  mutation.data.score >= 80 ? 'bg-green-100' :
                  mutation.data.score >= 50 ? 'bg-yellow-100' : 'bg-red-100'
                }`}>
                  {mutation.data.score >= 80 ? <CheckCircle className="w-8 h-8 text-green-600" /> :
                   mutation.data.score >= 50 ? <Lightbulb className="w-8 h-8 text-yellow-600" /> :
                   <XCircle className="w-8 h-8 text-red-600" />}
                </div>
                <div>
                  <p className="text-4xl font-bold text-gray-900">{mutation.data.score}/100</p>
                  <p className="text-sm text-gray-500">ATS Compatibility Score</p>
                </div>
              </>
            ) : (
              <div className="flex items-center gap-3 text-amber-600 bg-amber-50 rounded-lg p-4 w-full">
                <Lightbulb className="w-5 h-5 shrink-0" />
                <span className="text-sm">Score could not be calculated. Check the suggestions below.</span>
              </div>
            )}
          </div>

          {mutation.data.missing_keywords.length > 0 && (
            <div className="mb-6">
              <h3 className="text-sm font-medium text-gray-700 mb-2">Missing Keywords</h3>
              <div className="flex flex-wrap gap-2">
                {mutation.data.missing_keywords.map((kw) => (
                  <span key={kw} className="px-2 py-1 bg-red-50 text-red-700 rounded text-xs font-medium">
                    {kw}
                  </span>
                ))}
              </div>
            </div>
          )}

          {mutation.data.suggestions.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-2">Suggestions</h3>
              <ul className="space-y-2">
                {mutation.data.suggestions.map((s, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                    <Lightbulb className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
                    {s}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
