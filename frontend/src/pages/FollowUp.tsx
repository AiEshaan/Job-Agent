import { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { FollowUpDraft } from '../api/client';
import { Loader2, CheckCircle, XCircle, Send, Clock, RefreshCw, CheckCheck } from 'lucide-react';

export function FollowUpPage() {
  const [runId, setRunId] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const startMutation = useMutation({
    mutationFn: (daysThreshold: number) => api.followUpStart(daysThreshold),
    onSuccess: (data) => setRunId(data.run_id),
  });

  const statusQuery = useQuery({
    queryKey: ['follow-up', runId],
    queryFn: () => api.followUpStatus(runId!),
    enabled: !!runId,
    refetchInterval: (q) => q.state.data?.status === 'running' ? 3000 : false,
  });

  useEffect(() => {
    if (statusQuery.isError) setRunId(null);
  }, [statusQuery.isError]);

  const approveMutation = useMutation({
    mutationFn: ({ runId, approved }: { runId: string; approved: boolean }) =>
      api.followUpApprove(runId, approved),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['follow-up', runId] });
    },
  });

  const approveAllMutation = useMutation({
    mutationFn: ({ runId, approved }: { runId: string; approved: boolean }) =>
      api.followUpApproveAll(runId, approved),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['follow-up', runId] });
    },
  });

  const [days, setDays] = useState(7);

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Follow-Up Agent</h1>
      <p className="text-gray-500 mb-8">
        Automatically follow up on stale applications after N days of no response.
        Uses human-in-the-loop approval before sending each email.
      </p>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Start a Follow-Up Run</h2>
        <div className="flex items-end gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Days since last contact</label>
            <input
              type="number" min={1} max={30} value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="w-24 px-3 py-2 border border-gray-300 rounded-lg text-sm"
            />
          </div>
          <button
            onClick={() => startMutation.mutate(days)}
            disabled={startMutation.isPending}
            className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {startMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Start Follow-Up Run
          </button>
        </div>
      </div>

      {statusQuery.data && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="p-6 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Clock className="w-5 h-5 text-gray-400" />
                <h2 className="text-lg font-semibold text-gray-900">
                  Run {statusQuery.data.run_id?.slice(0, 8)}...
                </h2>
              </div>
              <span className={`px-2 py-1 rounded text-xs font-medium ${
                statusQuery.data.status === 'running' ? 'bg-blue-100 text-blue-700' :
                statusQuery.data.status === 'completed' ? 'bg-green-100 text-green-700' :
                'bg-gray-100 text-gray-600'
              }`}>
                {statusQuery.data.status}
              </span>
              {statusQuery.data.status === 'waiting' && (
                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => approveAllMutation.mutate({ runId: runId!, approved: true })}
                    disabled={approveAllMutation.isPending}
                    className="flex items-center gap-1 px-3 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                  >
                    <CheckCheck className="w-3 h-3" /> Approve All
                  </button>
                  <button
                    onClick={() => approveAllMutation.mutate({ runId: runId!, approved: false })}
                    disabled={approveAllMutation.isPending}
                    className="flex items-center gap-1 px-3 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
                  >
                    <XCircle className="w-3 h-3" /> Reject All
                  </button>
                </div>
              )}
            </div>
          </div>

          <div className="p-6 space-y-4">
            {statusQuery.data.drafts && statusQuery.data.drafts.length > 0 ? (
              statusQuery.data.drafts.map((draft: FollowUpDraft, i: number) => (
                <div key={i} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div>
                      <p className="font-medium text-gray-900">{draft.to}</p>
                      <p className="text-sm text-gray-500">{draft.subject}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      {draft.approved === true ? (
                        <span className="flex items-center gap-1 text-xs text-green-600">
                          <CheckCircle className="w-3 h-3" /> Approved
                        </span>
                      ) : draft.approved === false ? (
                        <span className="flex items-center gap-1 text-xs text-red-600">
                          <XCircle className="w-3 h-3" /> Rejected
                        </span>
                      ) : (
                        <div className="flex gap-2">
                          <button
                            onClick={() => approveMutation.mutate({ runId: runId!, approved: true })}
                            disabled={approveMutation.isPending}
                            className="flex items-center gap-1 px-3 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                          >
                            <CheckCircle className="w-3 h-3" /> Approve
                          </button>
                          <button
                            onClick={() => approveMutation.mutate({ runId: runId!, approved: false })}
                            disabled={approveMutation.isPending}
                            className="flex items-center gap-1 px-3 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
                          >
                            <XCircle className="w-3 h-3" /> Reject
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                  <pre className="text-sm text-gray-600 whitespace-pre-wrap font-sans bg-gray-50 rounded p-3 max-h-48 overflow-y-auto">
                    {draft.body}
                  </pre>
                </div>
              ))
            ) : statusQuery.data.status === 'waiting' ? (
              <div className="text-center py-8">
                <p className="text-gray-400">Drafts awaiting your approval above.</p>
              </div>
            ) : statusQuery.data.status === 'running' ? (
              <div className="flex items-center justify-center gap-2 py-8 text-gray-400">
                <Loader2 className="w-5 h-5 animate-spin" /> Processing...
              </div>
            ) : (
              <p className="text-gray-400 text-center py-4">
                {statusQuery.data.message || 'Run completed.'}
              </p>
            )}
          </div>
        </div>
      )}

      {!runId && !startMutation.isPending && (
        <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-100 text-center">
          <RefreshCw className="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-400">Start a follow-up run to see pending drafts.</p>
        </div>
      )}
    </div>
  );
}
