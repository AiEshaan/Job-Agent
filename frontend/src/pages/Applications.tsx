import { useState } from 'react';
import { useQueryClient, useMutation } from '@tanstack/react-query';
import { useApplications } from '../api/hooks';
import { api } from '../api/client';
import { Loader2, ChevronLeft, ChevronRight, AlertCircle } from 'lucide-react';

const PAGE_SIZE = 20;

const STATUSES = ['pending', 'submitted', 'interview', 'offered', 'rejected', 'withdrawn'];

const statusColors: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-700',
  submitted: 'bg-blue-100 text-blue-700',
  interview: 'bg-green-100 text-green-700',
  offered: 'bg-purple-100 text-purple-700',
  rejected: 'bg-red-100 text-red-700',
  withdrawn: 'bg-gray-100 text-gray-600',
};

export function ApplicationsPage() {
  const [statusFilter, setStatusFilter] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const queryClient = useQueryClient();

  const { data, isLoading, isError, error } = useApplications(statusFilter || undefined);
  const applications = data?.applications || [];
  const totalPages = Math.ceil(applications.length / PAGE_SIZE);
  const paginatedApps = applications.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) =>
      api.updateApplication(id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
    },
  });

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Applications</h1>

      <div className="flex items-center gap-2 mb-4">
        <button
          onClick={() => { setStatusFilter(null); setPage(0); }}
          className={`px-3 py-1.5 rounded-full text-xs font-medium transition ${!statusFilter ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
        >
          All
        </button>
        {STATUSES.map(s => (
          <button
            key={s}
            onClick={() => { setStatusFilter(s); setPage(0); }}
            className={`px-3 py-1.5 rounded-full text-xs font-medium transition ${statusFilter === s ? statusColors[s] || 'bg-gray-100 text-gray-600' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
          >
            {s}
          </button>
        ))}
      </div>

      {isError && (
        <div className="flex items-center gap-2 text-red-600 bg-red-50 rounded-lg px-3 py-2 mb-4">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <p className="text-sm">{error?.message || 'Failed to load applications'}</p>
        </div>
      )}

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-100">
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Position</th>
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Company</th>
                <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">Status</th>
                <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">Date</th>
                <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">ATS Score</th>
              </tr>
            </thead>
            <tbody>
              {paginatedApps.map((app) => (
                <tr key={app.id} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">{app.job_title || '-'}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{app.company || '-'}</td>
                  <td className="px-4 py-3 text-center">
                    <select
                      value={app.status}
                      onChange={(e) => updateStatus.mutate({ id: app.id, status: e.target.value })}
                      disabled={updateStatus.isPending}
                      className={`px-2 py-1 rounded text-xs font-medium border-0 cursor-pointer ${statusColors[app.status] || 'bg-gray-100 text-gray-600'}`}
                    >
                      {STATUSES.map(s => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </td>
                  <td className="px-4 py-3 text-center text-sm text-gray-500">
                    {app.applied_at ? new Date(app.applied_at).toLocaleDateString() : '-'}
                  </td>
                  <td className="px-4 py-3 text-center">
                    {app.ats_score != null ? (
                      <span className={`text-sm font-medium ${
                        app.ats_score >= 80 ? 'text-green-600' : app.ats_score >= 50 ? 'text-yellow-600' : 'text-red-600'
                      }`}>
                        {Math.round(app.ats_score)}%
                      </span>
                    ) : '-'}
                  </td>
                </tr>
              ))}
              {!applications.length && (
                <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">No applications yet.</td></tr>
              )}
            </tbody>
          </table>

          {totalPages > 1 && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-gray-100">
              <span className="text-xs text-gray-500">
                Page {page + 1} of {totalPages} ({applications.length} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setPage(p => Math.max(0, p - 1))}
                  disabled={page === 0}
                  className="p-1 rounded hover:bg-gray-100 disabled:opacity-30"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                  disabled={page >= totalPages - 1}
                  className="p-1 rounded hover:bg-gray-100 disabled:opacity-30"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
