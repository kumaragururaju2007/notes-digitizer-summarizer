import React, { useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';

export default function LogoutPage() {
  const { logout, setAuthView } = useAuth();

  useEffect(() => {
    async function performLogout() {
      await logout();
      setAuthView('login');
    }
    performLogout();
  }, [logout, setAuthView]);

  return (
    <div className="auth-form-content text-center py-8">
      <div className="btn-loading-spinner mx-auto mb-4">
        <span className="spinner-dot" />
      </div>
      <p className="auth-subtitle">Signing out of NoteWise AI...</p>
    </div>
  );
}
