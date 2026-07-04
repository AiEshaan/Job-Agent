import { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Loader2, CheckCircle, XCircle, Briefcase, ExternalLink, RefreshCw, Clock, ChevronDown, ChevronUp } from 'lucide-react';

export function AutoApplyPage() {
  const [runId, setRunId] = useState<string | null>(null);
  const [minFit, setMinFit] = useState(0.7);
  const [showHistory, setShowHistory] = useState(false);
  const queryClient = useQueryClient();

  const startMutation = useMutation({
    mutationFn: () => api.autoApplyGraphStart(minFit),
    onSuccess: (data) => setRunId(data.run_id),
  });

  const statusQuery = useQuery({
    queryKey: ['auto-apply', runId],
    queryFn: () => api.autoApplyGraphStatus(runId!),
    enabled: !!runId,
    refetchInterval: (q) => q.state.data?.status === 'awaiting_approval' || q.state.data?.status === 'completed' || q.state.data?.status === 'error' ? false : 2000,
  });

  useEffect(() => {
    if (statusQuery.isError) setRunId(null);
  }, [statusQuery.isError]);

  const approveMutation = useMutation({
    mutationFn: ({ runId, approved }: { runId: string; approved: boolean }) =>
      api.autoApplyGraphApprove(runId, approved),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auto-apply', runId] });
    },
  });

  const runsQuery = useQuery({
    queryKey: ['agent-runs'],
    queryFn: () => api.listRuns(),
    enabled: showHistory,
  });

  const state = statusQuery.data?.state as Record<string, unknown> | undefined;
  const highFitJobs = (state?.high_fit_jobs as Array<Record<string, unknown>>) || [];
  const currentIdx = Number(state?.current_job_index ?? state?.current_index ?? 0);
  const results = (state?.results as Array<Record<string, unknown>>) || [];
  const currentJob = highFitJobs[currentIdx] || highFitJobs[highFitJobs.length - 1];
  const coverLetter = typeof state?.cover_letter === 'string' ? state.cover_letter : '';

  const autoApplyRuns = (runsQuery.data?.runs || []).filter(
    (r: { graph_name: string }) => r.graph_name === 'auto_apply'
  );

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Auto-Apply Agent</h1>
      <p className="text-gray-500 mb-8">
        Automatically find high-fit jobs, generate cover letters, and submit applications — with human approval before each submission.
      </p>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Start an Auto-Apply Run</h2>
        <div className="flex items-end gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Minimum fit score</label>
            <select
              value={minFit}
              onChange={(e) => setMinFit(Number(e.target.value))}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              <option value={0.5}>50%</option>
              <option value={0.6}>60%</option>
              <option value={0.7}>70%</option>
              <option value={0.8}>80%</option>
              <option value={0.9}>90%</option>
            </select>
          </div>
          <button
            onClick={() => startMutation.mutate()}
            disabled={startMutation.isPending}
            className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {startMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Briefcase className="w-4 h-4" />}
            Start Auto-Apply Run
          </button>
        </div>
        {startMutation.isError && (
          <p className="mt-2 text-sm text-red-600">{startMutation.error.message}</p>
        )}
      </div>

      {statusQuery.data && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 mb-8">
          <div className="p-6 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Briefcase className="w-5 h-5 text-gray-400" />
                <h2 className="text-lg font-semibold text-gray-900">
                  Run {statusQuery.data.run_id?.slice(0, 8)}...
                </h2>
              </div>
              <div className="flex items-center gap-3">
                {highFitJobs.length > 0 && (
                  <span className="text-xs text-gray-500">
                    {Math.min(currentIdx + 1, highFitJobs.length)} / {highFitJobs.length} jobs
                  </span>
                )}
                <span className={`px-2 py-1 rounded text-xs font-medium ${
                  statusQuery.data.status === 'awaiting_approval' ? 'bg-yellow-100 text-yellow-700' :
                  statusQuery.data.status === 'completed' ? 'bg-green-100 text-green-700' :
                  statusQuery.data.status === 'error' ? 'bg-red-100 text-red-700' :
                  'bg-blue-100 text-blue-700'
                }`}>
                  {statusQuery.data.status}
                </span>
              </div>
            </div>
          </div>

          <div className="p-6 space-y-4">
            {highFitJobs.length > 0 && (
              <div>
                <h3 className="text-sm font-medium text-gray-700 mb-2">High-Fit Jobs Found ({highFitJobs.length})</h3>
                <div className="space-y-2">
                  {highFitJobs.map((job, i) => (
                    <div key={i} className={`flex items-center justify-between py-2 px-3 rounded ${
                      i === currentIdx && statusQuery.data.status === 'awaiting_approval' ? 'bg-yellow-50 border border-yellow-200' :
                      i < currentIdx ? 'bg-gray-50 opacity-60' : 'bg-gray-50'
                    }`}>
                      <div className="flex items-center gap-2">
                        {i < currentIdx && <CheckCircle className="w-3 h-3 text-green-500" />}
                        {i === currentIdx && statusQuery.data.status === 'awaiting_approval' && (
                          <Clock className="w-3 h-3 text-yellow-500" />
                        )}
                        <div>
                          <p className="text-sm font-medium text-gray-900">{String(job.title || 'Unknown')}</p>
                          <p className="text-xs text-gray-500">{String(job.company || '')}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        {job.fit_score != null && (
                          <span className="text-xs font-medium text-green-600">
                            {Math.round(Number(job.fit_score) * 100)}%
                          </span>
                        )}
                        {job.url ? (
                          <a href={String(job.url)} target="_blank" rel="noopener noreferrer"
                            className="text-blue-600 hover:text-blue-800">
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        ) : null}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {coverLetter && statusQuery.data.status === 'awaiting_approval' && currentJob && (
              <div className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h3 className="font-medium text-gray-900">Cover Letter Preview</h3>
                    <p className="text-xs text-gray-500 mt-0.5">
                      For: {String(currentJob.title)} at {String(currentJob.company)}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => approveMutation.mutate({ runId: runId!, approved: true })}
                      disabled={approveMutation.isPending}
                      className="flex items-center gap-1 px-3 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                    >
                      <CheckCircle className="w-3 h-3" /> Approve & Apply
                    </button>
                    <button
                      onClick={() => approveMutation.mutate({ runId: runId!, approved: false })}
                      disabled={approveMutation.isPending}
                      className="flex items-center gap-1 px-3 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
                    >
                      <XCircle className="w-3 h-3" /> Reject
                    </button>
                  </div>
                </div>
                <pre className="text-sm text-gray-600 whitespace-pre-wrap font-sans bg-gray-50 rounded p-3 max-h-64 overflow-y-auto">
                  {coverLetter}
                </pre>
              </div>
            )}

            {results.length > 0 && (
              <div>
                <h3 className="text-sm font-medium text-gray-700 mb-2">Application Results</h3>
                <div className="space-y-2">
                  {results.map((r, i) => (
                    <div key={i} className={`flex items-center gap-2 text-sm p-2 rounded ${
                      r.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'
                    }`}>
                      {r.success ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                      {String(r.message || (r.success ? 'Applied' : 'Failed'))}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {statusQuery.data.status === 'completed' && (
              <div className="text-center py-4">
                <CheckCircle className="w-8 h-8 text-green-500 mx-auto mb-2" />
                <p className="text-sm text-gray-600">Auto-apply run completed. {results.length} job(s) processed.</p>
              </div>
            )}

            {statusQuery.data.status === 'running' && (
              <div className="flex items-center justify-center gap-2 py-8 text-gray-400">
                <Loader2 className="w-5 h-5 animate-spin" /> Processing...
              </div>
            )}

            {statusQuery.data.status === 'error' && (
              <div className="text-center py-4">
                <XCircle className="w-8 h-8 text-red-400 mx-auto mb-2" />
                <p className="text-sm text-red-600">{statusQuery.data.error || 'An error occurred.'}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {!runId && !startMutation.isPending && (
        <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-100 text-center mb-8">
          <RefreshCw className="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-400 mb-2">Start an auto-apply run to see high-fit jobs and approval flow.</p>
          <p className="text-xs text-gray-300">Tip: First scrape jobs on the Jobs page, then return here to auto-apply.</p>
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        <button
          onClick={() => setShowHistory(!showHistory)}
          className="w-full flex items-center justify-between p-4 text-left"
        >
          <span className="text-sm font-medium text-gray-700">Previous Auto-Apply Runs</span>
          {showHistory ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
        </button>
        {showHistory && (
          <div className="border-t border-gray-100 p-4">
            {runsQuery.isLoading && <p className="text-sm text-gray-400">Loading...</p>}
            {runsQuery.data && autoApplyRuns.length === 0 && (
              <p className="text-sm text-gray-400">No previous runs.</p>
            )}
            {autoApplyRuns.map((run: { run_id: string; status: string; started_at?: string; completed_at?: string }) => (
              <div key={run.run_id} className="flex items-center justify-between py-2 px-3 bg-gray-50 rounded mb-2">
                <div>
                  <p className="text-sm font-medium text-gray-900">{run.run_id.slice(0, 8)}...</p>
                  <p className="text-xs text-gray-500">
                    {run.started_at ? new Date(run.started_at).toLocaleString() : ''}
                    {run.completed_at ? ` — ${new Date(run.completed_at).toLocaleString()}` : ''}
                  </p>
                </div>
                <span className={`px-2 py-1 rounded text-xs font-medium ${
                  run.status === 'completed' ? 'bg-green-100 text-green-700' :
                  run.status === 'error' ? 'bg-red-100 text-red-700' :
                  run.status === 'awaiting_approval' ? 'bg-yellow-100 text-yellow-700' :
                  'bg-blue-100 text-blue-700'
                }`}>
                  {run.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
