import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function LoginPage() {
  const { login } = useAuth();
  const { success, error: showError } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/dashboard';

  const [form, setForm] = useState({ username: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState('');

  const handleChange = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }));

  const handleSubmit = async e => {
    e.preventDefault();
    setErr('');
    setLoading(true);
    try {
      const data = await login(form);
      success(`Welcome back, ${data.user.first_name || data.user.username}!`);
      navigate(data.user.is_admin ? '/admin' : from, { replace: true });
    } catch (ex) {
      setErr(ex.message || 'Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <div className="sidebar-logo-mark">R</div>
          <span className="sidebar-logo-text">Resolve<span>IQ</span></span>
        </div>

        <h1 className="auth-heading">Sign in</h1>
        <p className="auth-subtext">Log in to access your complaint portal.</p>

        {err && (
          <div style={{ background: 'var(--danger-bg)', color: 'var(--danger)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)', border: '1px solid #f5c5c5' }}>
            {err}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Username or Email</label>
            <input
              className="form-control"
              name="username"
              autoComplete="username"
              value={form.username}
              onChange={handleChange}
              placeholder="Enter username or email"
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input
              className="form-control"
              type="password"
              name="password"
              autoComplete="current-password"
              value={form.password}
              onChange={handleChange}
              placeholder="Enter your password"
              required
            />
          </div>

          <button className="btn btn-primary btn-lg" type="submit" disabled={loading} style={{ width: '100%', marginTop: 'var(--space-2)', justifyContent: 'center' }}>
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        <p style={{ marginTop: 'var(--space-5)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', textAlign: 'center' }}>
          Don&apos;t have an account?{' '}
          <Link to="/register" style={{ color: 'var(--accent)', fontWeight: 600 }}>Register</Link>
        </p>

        <div style={{ marginTop: 'var(--space-5)', padding: 'var(--space-4)', background: 'var(--bg)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)' }}>
          <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: 'var(--space-2)' }}>Demo Credentials</div>
          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
            <strong>Admin:</strong> dinesh.reddy / Admin@1234<br />
            <strong>Primary User:</strong> manpreet.sidhu / User@1234<br />
            <strong>Staff:</strong> yogansh.mahajan, togi.rao, abhay.sanger, neeraj.negi / Staff@1234<br />
            <strong>Students:</strong> sameer.yadav, tushar.chauhan, aryan, shivam.yadav, sahil, sarthak / User@1234
          </div>
        </div>
      </div>
    </div>
  );
}
