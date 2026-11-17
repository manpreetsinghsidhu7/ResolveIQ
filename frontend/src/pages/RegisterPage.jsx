import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const { success } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({ full_name: '', email: '', username: '', password: '', confirm_password: '', department: '', phone: '' });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [globalErr, setGlobalErr] = useState('');

  const handleChange = e => {
    setForm(f => ({ ...f, [e.target.name]: e.target.value }));
    setErrors(errs => ({ ...errs, [e.target.name]: null }));
  };

  const handleSubmit = async e => {
    e.preventDefault();
    setGlobalErr('');
    setErrors({});
    setLoading(true);
    try {
      const data = await register(form);
      success(`Welcome to ResolveIQ, ${data.user.first_name || data.user.username}!`);
      navigate('/dashboard', { replace: true });
    } catch (ex) {
      if (ex.data?.errors) {
        setErrors(ex.data.errors);
      } else {
        setGlobalErr(ex.message || 'Registration failed.');
      }
    } finally {
      setLoading(false);
    }
  };

  const Field = ({ name, label, type = 'text', placeholder, required = false }) => (
    <div className="form-group">
      <label className="form-label">{label}{required && <span className="required">*</span>}</label>
      <input
        className={`form-control ${errors[name] ? 'error' : ''}`}
        type={type}
        name={name}
        value={form[name]}
        onChange={handleChange}
        placeholder={placeholder}
        autoComplete={type === 'password' ? 'new-password' : name}
      />
      {errors[name] && <span className="form-error">{Array.isArray(errors[name]) ? errors[name][0] : errors[name]}</span>}
    </div>
  );

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: 480 }}>
        <div className="auth-logo">
          <div className="sidebar-logo-mark">R</div>
          <span className="sidebar-logo-text">Resolve<span>IQ</span></span>
        </div>

        <h1 className="auth-heading">Create account</h1>
        <p className="auth-subtext">Register to submit and track your service requests.</p>

        {globalErr && (
          <div style={{ background: 'var(--danger-bg)', color: 'var(--danger)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-4)', border: '1px solid #f5c5c5' }}>
            {globalErr}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <Field name="full_name"  label="Full Name"        placeholder="Your full name"       required />
          <Field name="email"      label="Email"             type="email" placeholder="your@email.com" required />
          <Field name="username"   label="Username"          placeholder="Choose a username"    required />
          <Field name="password"   label="Password"          type="password" placeholder="Minimum 8 characters" required />
          <Field name="confirm_password" label="Confirm Password" type="password" placeholder="Repeat password" required />
          <hr className="divider" />
          <Field name="department" label="Department / School" placeholder="e.g. Engineering, Humanities" />
          <Field name="phone"      label="Contact Number"    placeholder="Optional" />

          <button className="btn btn-primary btn-lg" type="submit" disabled={loading} style={{ width: '100%', justifyContent: 'center', marginTop: 'var(--space-2)' }}>
            {loading ? 'Creating account…' : 'Create Account'}
          </button>
        </form>

        <p style={{ marginTop: 'var(--space-5)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', textAlign: 'center' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--accent)', fontWeight: 600 }}>Sign in</Link>
        </p>
      </div>
    </div>
  );
}
