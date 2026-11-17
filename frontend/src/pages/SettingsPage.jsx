import { useState, useEffect } from 'react';
import AppShell from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { auth as authApi } from '../services/api';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { success, error: showError } = useToast();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    department: '',
    phone: '',
  });
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || '',
        email: user.email || '',
        department: user.department || '',
        phone: user.phone || '',
      });
    }
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await authApi.updateProfile(form);
      await refreshUser();
      success('Profile updated successfully.');
    } catch (err) {
      showError(err.message || 'Failed to update profile.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell pageTitle="Settings">
      <div className="page-header">
        <div>
          <h1 className="page-title">Account Settings</h1>
          <p className="page-subtitle">Manage personal profile details, contact information, and affiliation.</p>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 540 }}>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Username</label>
            <input className="form-control" disabled value={user?.username || ''} style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }} />
            <span className="form-hint">Usernames are fixed and cannot be changed.</span>
          </div>

          <div className="form-group">
            <label className="form-label">Full Name</label>
            <input
              className="form-control"
              value={form.full_name}
              onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input
              className="form-control"
              type="email"
              value={form.email}
              onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Department / School</label>
            <input
              className="form-control"
              value={form.department}
              onChange={e => setForm(f => ({ ...f, department: e.target.value }))}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Phone</label>
            <input
              className="form-control"
              value={form.phone}
              onChange={e => setForm(f => ({ ...f, phone: e.target.value }))}
            />
          </div>

          <div style={{ marginTop: 'var(--space-5)' }}>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving…' : 'Save Changes'}
            </button>
          </div>
        </form>
      </div>
    </AppShell>
  );
}
