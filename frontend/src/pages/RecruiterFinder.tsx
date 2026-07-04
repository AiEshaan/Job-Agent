import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Loader2, Search, Mail, User, UserPlus, Check, AlertCircle, History } from 'lucide-react';

interface Recruiter {
  company: string;
  name: string;
  email: string;
  title: string;
  source: string;
}

export function RecruiterFinderPage() {
  const [company, setCompany] = useState('');
  const [domain, setDomain] = useState('');
  const [titleHints, setTitleHints] = useState('');
  const [results, setResults] = useState<Recruiter[] | null>(null);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const queryClient = useQueryClient();

  const historyQuery = useQuery({
    queryKey: ['contacts'],
    queryFn: () => api.contacts(),
  });

  const findMutation = useMutation({
    mutationFn: () => {
      const hints = titleHints.split(',').map(h => h.trim()).filter(Boolean);
      return api.findRecruiters(company, domain, hints.length > 0 ? hints : undefined);
    },
    onSuccess: (data) => setResults(data.recruiters),
  });

  const saveContact = useMutation({
    mutationFn: (recruiter: Recruiter) => {
      return api.createContact({
        name: recruiter.name,
        email: recruiter.email,
        company: recruiter.company,
        title: recruiter.title,
        source: recruiter.source,
      });
    },
    onSuccess: (_, recruiter) => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] });
      setSavedIds(prev => new Set(prev).add(recruiter.email));
    },
  });

  const previouslyFound = historyQuery.data?.contacts.filter(c => c.source === 'hunter') || [];

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Recruiter Finder</h1>
      <p className="text-gray-500 mb-8">
        Discover recruiter and hiring manager contacts at any company.
      </p>

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Find Recruiters</h2>
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Company Name *</label>
            <input
              type="text"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="e.g. Google"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Company Domain *</label>
            <input
              type="text"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              placeholder="e.g. google.com"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
            />
          </div>
        </div>
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-1">Title Hints (optional)</label>
          <input
            type="text"
            value={titleHints}
            onChange={(e) => setTitleHints(e.target.value)}
            placeholder="e.g. recruiter, talent acquisition, hiring manager"
            className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
          <p className="text-xs text-gray-400 mt-1">Comma-separated titles to search for. Defaults to recruiter, talent acquisition, hiring manager, hr.</p>
        </div>
        <button
          onClick={() => findMutation.mutate()}
          disabled={findMutation.isPending || !company || !domain}
          className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
        >
          {findMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
          Find Recruiters
        </button>

        {findMutation.isError && (
          <div className="mt-3 flex items-center gap-2 text-red-600 bg-red-50 rounded-lg px-3 py-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <p className="text-sm">{findMutation.error.message}</p>
          </div>
        )}
      </div>

      {results && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 mb-8">
          <div className="p-4 border-b border-gray-100">
            <h3 className="text-sm font-medium text-gray-700">
              Found {results.length} recruiter{results.length !== 1 ? 's' : ''} at {company}
            </h3>
          </div>
          {results.length === 0 && (
            <div className="text-center py-12">
              <User className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-400">No recruiters found. Try a different company or domain.</p>
            </div>
          )}
          {results.length > 0 && (
            <div className="divide-y divide-gray-50">
              {results.map((r, i) => (
                <div key={i} className="flex items-center justify-between px-4 py-3 hover:bg-gray-50">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-full bg-blue-100 flex items-center justify-center">
                      <User className="w-4 h-4 text-blue-600" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-900">{r.name || 'Unknown'}</p>
                      <p className="text-xs text-gray-500">{r.title}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <a
                      href={`mailto:${r.email}`}
                      className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800"
                    >
                      <Mail className="w-3 h-3" /> {r.email}
                    </a>
                    <span className="px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-600">
                      {r.source}
                    </span>
                    {savedIds.has(r.email) ? (
                      <span className="flex items-center gap-1 text-xs text-green-600">
                        <Check className="w-3 h-3" /> Saved
                      </span>
                    ) : (
                      <button
                        onClick={() => saveContact.mutate(r)}
                        disabled={saveContact.isPending}
                        className="flex items-center gap-1 px-2 py-1 text-xs bg-blue-50 text-blue-600 rounded hover:bg-blue-100 disabled:opacity-50"
                      >
                        <UserPlus className="w-3 h-3" /> Save
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {previouslyFound.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="p-4 border-b border-gray-100 flex items-center gap-2">
            <History className="w-4 h-4 text-gray-400" />
            <h3 className="text-sm font-medium text-gray-700">
              Previously Found ({previouslyFound.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-50">
            {previouslyFound.map((c) => (
              <div key={c.id} className="flex items-center justify-between px-4 py-3">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-gray-100 flex items-center justify-center">
                    <User className="w-4 h-4 text-gray-500" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-900">{c.name}</p>
                    <p className="text-xs text-gray-500">{c.title || c.company}</p>
                  </div>
                </div>
                <a
                  href={`mailto:${c.email}`}
                  className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800"
                >
                  <Mail className="w-3 h-3" /> {c.email}
                </a>
              </div>
            ))}
          </div>
        </div>
      )}

      {!results && !findMutation.isPending && (
        <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-100 text-center">
          <Search className="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-400">Enter a company name and domain to find recruiters.</p>
        </div>
      )}
    </div>
  );
}
