import { Briefcase, Send, Users, Mail, Loader2, AlertCircle } from 'lucide-react';
import { useStats, useJobs } from '../api/hooks';

export function DashboardPage() {
  const { data: stats, isLoading: statsLoading, isError: statsError, error: statsErr } = useStats();
  const { data: jobsData, isLoading: jobsLoading, isError: jobsError, error: jobsErr } = useJobs(0.7);

  const cards = [
    { label: 'Jobs Found', value: stats?.total_jobs_found ?? 0, icon: Briefcase, color: 'bg-blue-500' },
    { label: 'Applications', value: stats?.total_applications ?? 0, icon: Send, color: 'bg-green-500' },
    { label: 'Contacts', value: stats?.total_contacts ?? 0, icon: Users, color: 'bg-purple-500' },
    { label: 'Emails Sent', value: stats?.total_emails_sent ?? 0, icon: Mail, color: 'bg-orange-500' },
  ];

  const isLoading = statsLoading || jobsLoading;

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h1>

      {(statsError || jobsError) && (
        <div className="flex items-center gap-2 text-red-600 bg-red-50 rounded-lg px-3 py-2 mb-4">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <p className="text-sm">Failed to load dashboard: {statsErr?.message || jobsErr?.message}</p>
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center justify-center py-12 text-gray-400">
          <Loader2 className="w-6 h-6 animate-spin mr-2" /> Loading dashboard...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-4 gap-4 mb-8">
            {cards.map((card) => {
              const Icon = card.icon;
              return (
                <div key={card.label} className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
                  <div className="flex items-center justify-between mb-4">
                    <div className={`p-2 rounded-lg ${card.color} bg-opacity-10`}>
                      <Icon className={`w-6 h-6 ${card.color.replace('bg-', 'text-')}`} />
                    </div>
                  </div>
                  <p className="text-3xl font-bold text-gray-900">{card.value}</p>
                  <p className="text-sm text-gray-500 mt-1">{card.label}</p>
                </div>
              );
            })}
          </div>

          <div className="grid grid-cols-2 gap-6">
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">High-Fit Jobs</h2>
              {jobsData?.jobs.length ? (
                <div className="space-y-3">
                  {jobsData.jobs.slice(0, 5).map((job) => (
                    <div key={job.id} className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0">
                      <div>
                        <p className="font-medium text-gray-900">{job.title}</p>
                        <p className="text-sm text-gray-500">{job.company}</p>
                      </div>
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        job.fit_score >= 0.8 ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'
                      }`}>
                        {Math.round(job.fit_score * 100)}%
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-gray-400 text-sm">No high-fit jobs yet. Run a scrape first.</p>
              )}
            </div>

            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Activity</h2>
              {stats?.recent_activity?.length ? (
                <div className="space-y-3">
                  {stats.recent_activity.slice(0, 5).map((a, i) => (
                    <div key={i} className="flex items-center gap-3 py-2 border-b border-gray-50 last:border-0">
                      <div className={`p-1.5 rounded-full ${
                        a.type === 'Email' ? 'bg-blue-100' : 'bg-green-100'
                      }`}>
                        {a.type === 'Email' ? (
                          <Mail className="w-4 h-4 text-blue-600" />
                        ) : (
                          <Briefcase className="w-4 h-4 text-green-600" />
                        )}
                      </div>
                      <div>
                        <p className="text-sm font-medium text-gray-900">{a.title}</p>
                        <p className="text-xs text-gray-500">{a.company} • {a.date ? new Date(a.date).toLocaleDateString() : '—'}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-gray-400 text-sm">No activity yet.</p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
