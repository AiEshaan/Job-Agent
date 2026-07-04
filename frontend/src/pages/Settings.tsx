import { useEffect, useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Key, Save, Mail, Globe, Loader2, Check, AlertCircle, Lock } from 'lucide-react';
import { api } from '../api/client';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const originalKeysRef = useRef<Record<string, string>>({});

  const { data, isLoading, error } = useQuery({
    queryKey: ['settings'],
    queryFn: () => api.getSettings(),
  });

  const saveMutation = useMutation({
    mutationFn: (settings: Record<string, string>) => api.updateSettings(settings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] });
    },
  });

  const [openrouterKey, setOpenrouterKey] = useState('');
  const [gmailAddress, setGmailAddress] = useState('');
  const [gmailAppPassword, setGmailAppPassword] = useState('');
  const [hunterKey, setHunterKey] = useState('');
  const [autoApproveFollowUp, setAutoApproveFollowUp] = useState(false);
  const [previewEmails, setPreviewEmails] = useState(true);
  const [requireApproval, setRequireApproval] = useState(true);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState('');

  const changePwMutation = useMutation({
    mutationFn: ({ current, nw }: { current: string; nw: string }) => api.changePassword(current, nw),
    onSuccess: () => {
      setPwSuccess('Password changed successfully');
      setPwError('');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
    },
    onError: (err: any) => {
      setPwError(err.message || 'Failed to change password');
      setPwSuccess('');
    },
  });

  useEffect(() => {
    if (data?.settings) {
      const s = data.settings;
      setOpenrouterKey(s.OPENROUTER_API_KEY || '');
      setGmailAddress(s.GMAIL_ADDRESS || '');
      setGmailAppPassword(s.GMAIL_APP_PASSWORD || '');
      setHunterKey(s.HUNTER_API_KEY || '');
      setAutoApproveFollowUp(s.AUTO_APPROVE_FOLLOW_UP === 'true');
      setPreviewEmails(s.PREVIEW_EMAILS !== 'false');
      setRequireApproval(s.REQUIRE_APPROVAL !== 'false');
      originalKeysRef.current = {
        OPENROUTER_API_KEY: s.OPENROUTER_API_KEY || '',
        GMAIL_ADDRESS: s.GMAIL_ADDRESS || '',
        GMAIL_APP_PASSWORD: s.GMAIL_APP_PASSWORD || '',
        HUNTER_API_KEY: s.HUNTER_API_KEY || '',
        AUTO_APPROVE_FOLLOW_UP: s.AUTO_APPROVE_FOLLOW_UP || '',
        PREVIEW_EMAILS: s.PREVIEW_EMAILS || '',
        REQUIRE_APPROVAL: s.REQUIRE_APPROVAL || '',
      };
    }
  }, [data]);

  const handleSave = () => {
    const orig = originalKeysRef.current;
    const updates: Record<string, string> = {};

    const keyMap: [string, string][] = [
      ['OPENROUTER_API_KEY', openrouterKey],
      ['GMAIL_ADDRESS', gmailAddress],
      ['GMAIL_APP_PASSWORD', gmailAppPassword],
      ['HUNTER_API_KEY', hunterKey],
      ['AUTO_APPROVE_FOLLOW_UP', autoApproveFollowUp ? 'true' : 'false'],
      ['PREVIEW_EMAILS', previewEmails ? 'true' : 'false'],
      ['REQUIRE_APPROVAL', requireApproval ? 'true' : 'false'],
    ];

    for (const [key, value] of keyMap) {
      const trimmed = value.trim();
      const origVal = orig[key] || '';
      if (trimmed !== origVal) {
        updates[key] = trimmed;
      }
    }

    if (Object.keys(updates).length === 0) return;
    saveMutation.mutate(updates);
  };

  const hasChanges = (() => {
    const orig = originalKeysRef.current;
    return (
      openrouterKey.trim() !== (orig.OPENROUTER_API_KEY || '') ||
      gmailAddress.trim() !== (orig.GMAIL_ADDRESS || '') ||
      gmailAppPassword.trim() !== (orig.GMAIL_APP_PASSWORD || '') ||
      hunterKey.trim() !== (orig.HUNTER_API_KEY || '') ||
      String(autoApproveFollowUp) !== (orig.AUTO_APPROVE_FOLLOW_UP || 'false') ||
      String(previewEmails) !== (orig.PREVIEW_EMAILS || 'true') ||
      String(requireApproval) !== (orig.REQUIRE_APPROVAL || 'true')
    );
  })();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center gap-2 text-red-600 bg-red-50 rounded-lg p-4">
        <AlertCircle className="w-5 h-5" />
        <span className="text-sm">Failed to load settings</span>
      </div>
    );
  }

  const isConfigured = openrouterKey && openrouterKey.startsWith('sk-or-v1-');

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Settings</h1>
      <p className="text-gray-500 mb-8">Configure API keys and preferences for the AI Job Agent.</p>

      {!isConfigured && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6">
          <div className="flex items-center gap-2 text-amber-700">
            <AlertCircle className="w-5 h-5" />
            <span className="text-sm font-medium">No API key configured</span>
          </div>
          <p className="text-sm text-amber-600 mt-1">
            Add your OpenRouter API key below to enable AI features. Get a free key at{' '}
            <a href="https://openrouter.ai/keys" target="_blank" rel="noopener noreferrer" className="underline">
              openrouter.ai/keys
            </a>
          </p>
        </div>
      )}

      <div className="space-y-6">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Key className="w-5 h-5 text-blue-600" /> API Keys
          </h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">OpenRouter API Key</label>
              <input
                type="password" value={openrouterKey}
                onChange={(e) => setOpenrouterKey(e.target.value)}
                placeholder="sk-or-v1-..."
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <p className="text-xs text-gray-400 mt-1">Required for all AI features. Saved to .env on server.</p>
              {openrouterKey && !openrouterKey.startsWith('sk-or-v1-') && openrouterKey !== (originalKeysRef.current.OPENROUTER_API_KEY || '') && (
                <p className="text-xs text-amber-500 mt-1">Key should start with sk-or-v1-</p>
              )}
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Hunter.io API Key</label>
              <input
                type="password" value={hunterKey}
                onChange={(e) => setHunterKey(e.target.value)}
                placeholder="hunter-..."
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <p className="text-xs text-gray-400 mt-1">Required for recruiter finding. Saved to .env on server.</p>
              {hunterKey && !hunterKey.startsWith('hunter-') && hunterKey !== (originalKeysRef.current.HUNTER_API_KEY || '') && (
                <p className="text-xs text-amber-500 mt-1">Key should start with hunter-</p>
              )}
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Mail className="w-5 h-5 text-blue-600" /> Email Settings
          </h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Gmail Address</label>
              <input
                type="email" value={gmailAddress}
                onChange={(e) => setGmailAddress(e.target.value)}
                placeholder="you@gmail.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <p className="text-xs text-gray-400 mt-1">Used for sending cold emails and follow-ups.</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Gmail App Password</label>
              <input
                type="password" value={gmailAppPassword}
                onChange={(e) => setGmailAppPassword(e.target.value)}
                placeholder="xxxx-xxxx-xxxx-xxxx"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
              <p className="text-xs text-gray-400 mt-1">16-character app password from Google Account settings. Required for sending emails.</p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Globe className="w-5 h-5 text-blue-600" /> Preferences
          </h2>

          <div className="space-y-3">
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={autoApproveFollowUp}
                onChange={(e) => setAutoApproveFollowUp(e.target.checked)}
                className="rounded border-gray-300"
              />
              <span className="text-sm text-gray-700">Auto-approve follow-ups</span>
            </label>
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={previewEmails}
                onChange={(e) => setPreviewEmails(e.target.checked)}
                className="rounded border-gray-300"
              />
              <span className="text-sm text-gray-700">Preview emails before sending</span>
            </label>
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={requireApproval}
                onChange={(e) => setRequireApproval(e.target.checked)}
                className="rounded border-gray-300"
              />
              <span className="text-sm text-gray-700">Require approval for job applications</span>
            </label>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Lock className="w-5 h-5 text-blue-600" /> Change Password
          </h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Current Password</label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="Enter current password"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">New Password</label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="At least 6 characters"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Confirm New Password</label>
              <input
                type="password"
                value={confirmNewPassword}
                onChange={(e) => setConfirmNewPassword(e.target.value)}
                placeholder="Repeat new password"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
              />
            </div>

            {pwError && <p className="text-sm text-red-600">{pwError}</p>}
            {pwSuccess && <p className="text-sm text-green-600">{pwSuccess}</p>}

            <button
              onClick={() => {
                setPwError('');
                setPwSuccess('');
                if (!currentPassword || !newPassword) {
                  setPwError('Please fill in all fields');
                  return;
                }
                if (newPassword !== confirmNewPassword) {
                  setPwError('New passwords do not match');
                  return;
                }
                if (newPassword.length < 6) {
                  setPwError('New password must be at least 6 characters');
                  return;
                }
                changePwMutation.mutate({ current: currentPassword, nw: newPassword });
              }}
              disabled={changePwMutation.isPending || !currentPassword || !newPassword}
              className="flex items-center gap-2 px-4 py-2 bg-gray-800 text-white rounded-lg text-sm hover:bg-gray-900 disabled:opacity-50"
            >
              {changePwMutation.isPending ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Lock className="w-4 h-4" />
              )}
              {changePwMutation.isPending ? 'Changing...' : 'Change Password'}
            </button>
          </div>
        </div>

        <button
          onClick={handleSave}
          disabled={saveMutation.isPending || !hasChanges}
          className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
        >
          {saveMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : saveMutation.isSuccess ? (
            <Check className="w-4 h-4" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          {saveMutation.isPending ? 'Saving...' : saveMutation.isSuccess ? 'Saved!' : 'Save Settings'}
        </button>

        {saveMutation.isError && (
          <p className="text-sm text-red-600 mt-2">Failed to save settings: {saveMutation.error.message}</p>
        )}
      </div>
    </div>
  );
}
