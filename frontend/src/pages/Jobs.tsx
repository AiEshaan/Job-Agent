import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Search, ExternalLink, Loader2, Send, AlertCircle } from 'lucide-react';

const PAGE_SIZE = 20;

export function JobsPage() {
  const [company, setCompany] = useState('');
  const [filterCompany, setFilterCompany] = useState('');
  const [minFit, setMinFit] = useState(0);
  const [page, setPage] = useState(0);
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['jobs', minFit, filterCompany, page],
    queryFn: () => api.jobs({
      min_fit: minFit || undefined,
      company: filterCompany || undefined,
      offset: page * PAGE_SIZE,
    }),
  });

  const scrapeMutation = useMutation({
    mutationFn: (companies: string[]) => api.jobDiscovery(companies),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['jobs'] }),
  });

  const applyMutation = useMutation({
    mutationFn: (jobId: number) => api.createApplication(jobId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['applications'] }),
  });

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  const handleScrape = () => {
    if (!company.trim()) return;
    setPage(0);
    scrapeMutation.mutate([company.trim()]);
  };

  const handleFilter = () => {
    setPage(0);
    setFilterCompany(company.trim());
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Jobs</h1>
        <div className="flex gap-3">
          <input
            type="text"
            placeholder="e.g. google, netflix, airbnb"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') handleScrape(); }}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
          <button
            onClick={handleScrape}
            disabled={scrapeMutation.isPending || !company.trim()}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {scrapeMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
            {scrapeMutation.isPending ? 'Scraping...' : 'Scrape'}
          </button>
          <button
            onClick={handleFilter}
            className="px-4 py-2 border border-gray-300 rounded-lg text-sm hover:bg-gray-50"
          >
            Filter
          </button>
        </div>
        <p className="text-xs text-gray-400 mt-1">Works with companies on Greenhouse or Lever (e.g. google, netflix, airbnb)</p>
      </div>

      {scrapeMutation.isPending && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 mb-4 flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
          <p className="text-sm text-blue-700">Scraping {company}... This may take a minute.</p>
        </div>
      )}

      {scrapeMutation.isError && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600" />
          <p className="text-sm text-red-700">Scrape failed: {scrapeMutation.error.message}</p>
        </div>
      )}

      {scrapeMutation.isSuccess && scrapeMutation.data && (
        <div className="bg-green-50 border border-green-200 rounded-lg px-4 py-3 mb-4">
          <p className="text-sm text-green-700">
            Found {scrapeMutation.data.jobs_found || 0} jobs for {company}
          </p>
        </div>
      )}

      <div className="mb-4 flex items-center gap-4">
        <label className="text-sm text-gray-500">Min fit score:</label>
        <select
          value={minFit}
          onChange={(e) => { setMinFit(Number(e.target.value)); setPage(0); }}
          className="px-2 py-1 border rounded text-sm"
        >
          <option value={0}>All</option>
          <option value={0.5}>50%</option>
          <option value={0.7}>70%</option>
          <option value={0.9}>90%</option>
        </select>
        {filterCompany && (
          <span className="text-xs text-gray-400">
            Filtered by: {filterCompany} ({data?.total || 0} results)
            <button onClick={() => { setFilterCompany(''); setCompany(''); setPage(0); }} className="ml-2 text-blue-600 hover:underline">clear</button>
          </span>
        )}
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
        </div>
      ) : (
        <>
          <div className="bg-white rounded-xl shadow-sm border border-gray-100">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-100">
                  <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Title</th>
                  <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Company</th>
                  <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Source</th>
                  <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">Fit Score</th>
                  <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">Link</th>
                  <th className="text-center px-4 py-3 text-sm font-medium text-gray-500">Action</th>
                </tr>
              </thead>
              <tbody>
                {data?.jobs.map((job) => (
                  <tr key={job.id} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">{job.title}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{job.company}</td>
                    <td className="px-4 py-3 text-sm text-gray-500">{job.source || '-'}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        job.fit_score >= 0.8 ? 'bg-green-100 text-green-700' :
                        job.fit_score >= 0.5 ? 'bg-yellow-100 text-yellow-700' :
                        'bg-gray-100 text-gray-600'
                      }`}>
                        {Math.round(job.fit_score * 100)}%
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <a href={job.url} target="_blank" rel="noopener noreferrer"
                         className="text-blue-600 hover:text-blue-800">
                        <ExternalLink className="w-4 h-4 inline" />
                      </a>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <button
                        onClick={() => applyMutation.mutate(job.id)}
                        disabled={applyMutation.isPending}
                        className="flex items-center gap-1 mx-auto text-xs px-2 py-1 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                      >
                        {applyMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                        Apply
                      </button>
                    </td>
                  </tr>
                ))}
                {!data?.jobs.length && (
                  <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">No jobs found. Scrape a company to get started.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {data && data.total > PAGE_SIZE && (
            <div className="flex items-center justify-between mt-4">
              <p className="text-sm text-gray-500">
                Showing {page * PAGE_SIZE + 1}-{Math.min((page + 1) * PAGE_SIZE, data.total)} of {data.total}
              </p>
              <div className="flex gap-2">
                <button
                  onClick={() => setPage(p => Math.max(0, p - 1))}
                  disabled={page === 0}
                  className="px-3 py-1 border border-gray-300 rounded text-sm disabled:opacity-50 hover:bg-gray-50"
                >
                  Prev
                </button>
                <span className="px-3 py-1 text-sm text-gray-600">
                  {page + 1} / {totalPages}
                </span>
                <button
                  onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                  disabled={page >= totalPages - 1}
                  className="px-3 py-1 border border-gray-300 rounded text-sm disabled:opacity-50 hover:bg-gray-50"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
