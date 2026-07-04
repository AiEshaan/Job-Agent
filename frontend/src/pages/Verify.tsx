import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { CheckCircle, XCircle } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

export function VerifyPage() {
  const { token } = useParams<{ token: string }>();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (!token) {
      setStatus('error');
      setMessage('No verification token provided');
      return;
    }

    fetch(`${API_BASE}/auth/verify/${token}`)
      .then((res) => {
        if (res.ok) {
          setStatus('success');
          setMessage('Email verified! Redirecting to login...');
          setTimeout(() => window.location.href = '/login', 2000);
        } else {
          setStatus('error');
          setMessage('Invalid or expired verification link');
        }
      })
      .catch(() => {
        setStatus('error');
        setMessage('Failed to verify email');
      });
  }, [token]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="w-full max-w-md bg-white rounded-xl shadow-lg p-8 text-center">
        {status === 'loading' && (
          <div className="space-y-3">
            <div className="animate-spin w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full mx-auto" />
            <p className="text-gray-600">Verifying your email...</p>
          </div>
        )}
        {status === 'success' && (
          <div className="space-y-3">
            <CheckCircle className="w-12 h-12 text-green-500 mx-auto" />
            <h2 className="text-xl font-bold text-gray-900">Email Verified</h2>
            <p className="text-gray-600">{message}</p>
          </div>
        )}
        {status === 'error' && (
          <div className="space-y-3">
            <XCircle className="w-12 h-12 text-red-500 mx-auto" />
            <h2 className="text-xl font-bold text-gray-900">Verification Failed</h2>
            <p className="text-gray-600">{message}</p>
            <Link
              to="/login"
              className="inline-block mt-4 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Go to Login
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
