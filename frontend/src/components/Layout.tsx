import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import {
  LayoutDashboard, Briefcase, FileText, Users,
  Mail, BarChart3, Send, Settings, UserCheck, User,
  History, Search, LogOut, Menu, X
} from 'lucide-react';
import { api, logout as apiLogout, isAuthenticated } from '../api/client';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/jobs', label: 'Jobs', icon: Briefcase },
  { path: '/applications', label: 'Applications', icon: FileText },
  { path: '/contacts', label: 'Contacts', icon: Users },
  { path: '/ats-scorer', label: 'ATS Scorer', icon: BarChart3 },
  { path: '/cover-letter', label: 'Cover Letter', icon: Mail },
  { path: '/follow-up', label: 'Follow-Up', icon: Send },
  { path: '/cold-email', label: 'Cold Email', icon: Mail },
  { path: '/auto-apply', label: 'Auto-Apply', icon: UserCheck },
  { path: '/email-history', label: 'Email History', icon: History },
  { path: '/recruiter-finder', label: 'Recruiter Finder', icon: Search },
  { path: '/profile', label: 'Profile', icon: User },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (isAuthenticated()) {
      api.getMe().then((me) => setUserEmail(me.email)).catch(() => {
        apiLogout();
      });
    }
  }, [location.pathname]);

  if (!isAuthenticated()) {
    return <>{children}</>;
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/20 z-30 lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}
      <nav className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-white border-r border-gray-200 p-4 flex flex-col transform transition-transform duration-200 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}>
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-xl font-bold text-gray-900">AI Job Agent</h1>
            <p className="text-sm text-gray-500">Career OS Dashboard</p>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden p-1 text-gray-500 hover:text-gray-700">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="flex-1 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-blue-50 text-blue-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <Icon className="w-5 h-5" />
                {item.label}
              </Link>
            );
          })}
        </div>
        <div className="border-t border-gray-200 pt-4 space-y-1">
          {userEmail && (
            <div className="px-3 py-2 text-xs text-gray-500 truncate">{userEmail}</div>
          )}
          <Link
            to="/settings"
            className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100"
          >
            <Settings className="w-5 h-5" />
            Settings
          </Link>
          <button
            onClick={() => apiLogout()}
            className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-red-600 hover:bg-red-50 w-full"
          >
            <LogOut className="w-5 h-5" />
            Sign Out
          </button>
        </div>
      </nav>
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center gap-3 p-4 border-b bg-white">
          <button onClick={() => setSidebarOpen(true)} className="p-1 text-gray-600 hover:text-gray-900">
            <Menu className="w-6 h-6" />
          </button>
          <h1 className="text-lg font-bold text-gray-900">AI Job Agent</h1>
        </header>
        <main className="flex-1 overflow-auto p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
