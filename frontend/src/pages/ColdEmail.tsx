import { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Loader2, CheckCircle, XCircle, Send, Mail, RefreshCw, AlertCircle } from 'lucide-react';

export function ColdEmailPage() {
  const [runId, setRunId] = useState<string | null>(null);
  const [name, setName] = useState('');
  const [company, setCompany] = useState('');
  const [domain, setDomain] = useState('');
  const [title, setTitle] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [customMessage, setCustomMessage] = useState('');
  const [confirmSend, setConfirmSend] = useState(false);
  const queryClient = useQueryClient();

  const startMutation = useMutation({
    mutationFn: () => api.coldEmailGraphStart(name, company, domain, title, customMessage, contactEmail),
    onSuccess: (data) => setRunId(data.run_id),
  });

  const statusQuery = useQuery({
    queryKey: ['cold-email', runId],
    queryFn: () => api.coldEmailGraphStatus(runId!),
    enabled: !!runId,
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      if (status === 'awaiting_approval' || status === 'completed' || status === 'error') return false;
      return 2000;
    },
  });

  useEffect(() => {
    if (statusQuery.isError) setRunId(null);
  }, [statusQuery.isError]);

  const approveMutation = useMutation({
    mutationFn: ({ runId, approved }: { runId: string; approved: boolean }) =>
      api.coldEmailGraphApprove(runId, approved),
    onSuccess: () => {
      setConfirmSend(false);
      queryClient.invalidateQueries({ queryKey: ['cold-email', runId] });
    },
  });

  const state = statusQuery.data?.state as Record<string, string | boolean | undefined> | undefined;

  const handleApprove = () => {
    if (!confirmSend) {
      setConfirmSend(true);
      return;
    }
    approveMutation.mutate({ runId: runId!, approved: true });
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Cold Email Agent</h1>
      <p className="text-gray-500 mb-8">
        Find a recruiter's email, draft a personalized cold email, and get human approval before sending.
      </p>

      {startMutation.isError && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-6 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
          <p className="text-sm text-red-700">Failed to start: {startMutation.error.message}</p>
        </div>
      )}

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Start a Cold Email Run</h2>
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Recruiter Name *</label>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              placeholder="e.g. Jane Smith" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Company *</label>
            <input type="text" value={company} onChange={(e) => setCompany(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              placeholder="e.g. Google" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Company Domain *</label>
            <input type="text" value={domain} onChange={(e) => setDomain(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              placeholder="e.g. google.com" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Job Title (optional)</label>
            <input type="text" value={title} onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              placeholder="e.g. Software Engineer" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email (optional)</label>
            <input type="email" value={contactEmail} onChange={(e) => setContactEmail(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              placeholder="Leave blank to auto-find via Hunter.io" />
          </div>
        </div>
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-1">Custom Message (optional)</label>
          <textarea value={customMessage} onChange={(e) => setCustomMessage(e.target.value)} rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
            placeholder="Any specific details to include in the email..." />
        </div>
        <button
          onClick={() => startMutation.mutate()}
          disabled={startMutation.isPending || !name || !company || !domain}
          className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
        >
          {startMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          Start Cold Email Run
        </button>
      </div>

      {statusQuery.data && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="p-6 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Mail className="w-5 h-5 text-gray-400" />
                <h2 className="text-lg font-semibold text-gray-900">
                  Run {statusQuery.data.run_id?.slice(0, 8)}...
                </h2>
              </div>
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

          <div className="p-6 space-y-4">
            {state?.email_found === false && (
              <div className="text-center py-4">
                <XCircle className="w-8 h-8 text-red-400 mx-auto mb-2" />
                <p className="text-sm text-gray-600">Could not find an email address for this recruiter.</p>
                {state?.error && <p className="text-xs text-red-500 mt-1">{String(state.error)}</p>}
              </div>
            )}

            {state?.already_emailed === true && (
              <div className="text-center py-4">
                <CheckCircle className="w-8 h-8 text-yellow-400 mx-auto mb-2" />
                <p className="text-sm text-gray-600">This recruiter has already been emailed recently.</p>
              </div>
            )}

            {typeof state?.draft_body === 'string' && state.draft_body && statusQuery.data.status === 'awaiting_approval' && (
              <div className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <p className="font-medium text-gray-900">To: {String(state.contact_email || 'unknown')}</p>
                    <p className="text-sm text-gray-500">Subject: {String(state.draft_subject)}</p>
                  </div>
                  <div className="flex gap-2">
                    {confirmSend ? (
                      <>
                        <button
                          onClick={handleApprove}
                          disabled={approveMutation.isPending}
                          className="flex items-center gap-1 px-3 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                        >
                          {approveMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle className="w-3 h-3" />}
                          Confirm Send
                        </button>
                        <button
                          onClick={() => setConfirmSend(false)}
                          className="px-3 py-1 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                        >
                          Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          onClick={handleApprove}
                          disabled={approveMutation.isPending}
                          className="flex items-center gap-1 px-3 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                        >
                          <CheckCircle className="w-3 h-3" /> Approve & Send
                        </button>
                        <button
                          onClick={() => approveMutation.mutate({ runId: runId!, approved: false })}
                          disabled={approveMutation.isPending}
                          className="flex items-center gap-1 px-3 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
                        >
                          <XCircle className="w-3 h-3" /> Reject
                        </button>
                      </>
                    )}
                  </div>
                </div>
                <pre className="text-sm text-gray-600 whitespace-pre-wrap font-sans bg-gray-50 rounded p-3 max-h-64 overflow-y-auto">
                  {String(state.draft_body)}
                </pre>
              </div>
            )}

            {statusQuery.data.status === 'completed' && (
              <div className="text-center py-4">
                <CheckCircle className="w-8 h-8 text-green-500 mx-auto mb-2" />
                <p className="text-sm text-gray-600">
                  {state?.sent ? 'Email sent successfully!' : 'Run completed.'}
                </p>
              </div>
            )}

            {statusQuery.data.status === 'running' && (
              <div className="flex items-center justify-center gap-2 py-8 text-gray-400">
                <Loader2 className="w-5 h-5 animate-spin" /> Processing...
              </div>
            )}
          </div>
        </div>
      )}

      {!runId && !startMutation.isPending && (
        <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-100 text-center">
          <RefreshCw className="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-400">Start a cold email run to see the draft and approval flow.</p>
        </div>
      )}
    </div>
  );
}
