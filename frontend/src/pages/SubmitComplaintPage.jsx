import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { complaints as complaintApi, categories as catApi, knowledge as kbApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { Upload, X, Lightbulb } from 'lucide-react';

const SEVERITY_OPTIONS = [
  { value: 'low', label: 'Low — Minor inconvenience, not urgent' },
  { value: 'medium', label: 'Medium — Noticeable issue, needs attention' },
  { value: 'high', label: 'High — Significant disruption' },
  { value: 'critical', label: 'Critical — Immediate safety/operational risk' },
];

export default function SubmitComplaintPage() {
  const navigate = useNavigate();
  const { success, error: showError } = useToast();

  const [form, setForm] = useState({ title: '', category: '', description: '', location: '', severity: 'medium' });
  const [image, setImage] = useState(null);
  const [attachment, setAttachment] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [categories, setCategories] = useState([]);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [kbSuggestions, setKbSuggestions] = useState([]);
  const [showKb, setShowKb] = useState(false);

  useEffect(() => {
    catApi.list().then(d => setCategories(d.categories.filter(c => c.is_active))).catch(() => {});
  }, []);

  // Suggest KB articles when category or title changes
  useEffect(() => {
    const timer = setTimeout(() => {
      if (!form.category && !form.title) return;
      kbApi.suggest({ category: form.category, q: form.title })
        .then(d => { setKbSuggestions(d.suggestions || []); setShowKb(d.suggestions?.length > 0); })
        .catch(() => {});
    }, 500);
    return () => clearTimeout(timer);
  }, [form.category, form.title]);

  const handleChange = e => {
    setForm(f => ({ ...f, [e.target.name]: e.target.value }));
    setErrors(errs => ({ ...errs, [e.target.name]: null }));
  };

  const handleImage = e => {
    const file = e.target.files[0];
    if (!file) return;
    setImage(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const handleAttachment = e => {
    const file = e.target.files[0];
    if (file) setAttachment(file);
  };

  const handleSubmit = async e => {
    e.preventDefault();
    setErrors({});
    setLoading(true);

    const formData = new FormData();
    Object.entries(form).forEach(([k, v]) => formData.append(k, v));
    if (image) formData.append('supporting_image', image);
    if (attachment) formData.append('supporting_attachment', attachment);

    try {
      const data = await complaintApi.create(formData);
      success(`Request submitted — ${data.complaint.reference_number}`);
      navigate(`/complaints/${data.complaint.reference_number}`);
    } catch (ex) {
      if (ex.data?.errors) setErrors(ex.data.errors);
      else showError(ex.message || 'Submission failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const FieldError = ({ name }) => errors[name]
    ? <span className="form-error">{errors[name]}</span>
    : null;

  return (
    <AppShell pageTitle="Submit Request">
      <div className="page-header">
        <div>
          <h1 className="page-title">Submit a Request</h1>
          <p className="page-subtitle">Describe the issue and we'll route it to the right team.</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: 'var(--space-5)', alignItems: 'start' }}>
        {/* Main form */}
        <form onSubmit={handleSubmit}>
          <div className="card">
            <div className="card-title" style={{ marginBottom: 'var(--space-5)', paddingBottom: 'var(--space-4)', borderBottom: '1px solid var(--border)' }}>
              Request Details
            </div>

            <div className="form-group">
              <label className="form-label">Title <span className="required">*</span></label>
              <input className={`form-control ${errors.title ? 'error' : ''}`} name="title" value={form.title} onChange={handleChange} placeholder="Briefly describe the problem" />
              <FieldError name="title" />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
              <div className="form-group">
                <label className="form-label">Category <span className="required">*</span></label>
                <select className={`form-control ${errors.category ? 'error' : ''}`} name="category" value={form.category} onChange={handleChange}>
                  <option value="">Select category…</option>
                  {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
                <FieldError name="category" />
              </div>

              <div className="form-group">
                <label className="form-label">Severity <span className="required">*</span></label>
                <select className="form-control" name="severity" value={form.severity} onChange={handleChange}>
                  {SEVERITY_OPTIONS.map(s => <option key={s.value} value={s.value}>{s.label}</option>)}
                </select>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Location <span className="required">*</span></label>
              <input className={`form-control ${errors.location ? 'error' : ''}`} name="location" value={form.location} onChange={handleChange} placeholder="Building, floor, room number, etc." />
              <FieldError name="location" />
            </div>

            <div className="form-group">
              <label className="form-label">Description <span className="required">*</span></label>
              <textarea className={`form-control ${errors.description ? 'error' : ''}`} name="description" value={form.description} onChange={handleChange} rows={5} placeholder="Provide a detailed description of the problem. Include when it started, how often it occurs, and any relevant details." />
              <FieldError name="description" />
            </div>
          </div>

          {/* File uploads */}
          <div className="card" style={{ marginTop: 'var(--space-4)' }}>
            <div className="card-title" style={{ marginBottom: 'var(--space-4)', paddingBottom: 'var(--space-4)', borderBottom: '1px solid var(--border)' }}>
              Supporting Files <span style={{ fontWeight: 400, color: 'var(--text-muted)' }}>(optional)</span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
              <div className="form-group">
                <label className="form-label">Photo / Image</label>
                <div style={{ border: '2px dashed var(--border)', borderRadius: 'var(--radius-md)', padding: 'var(--space-4)', textAlign: 'center', cursor: 'pointer', position: 'relative' }}
                  onClick={() => document.getElementById('img-upload').click()}>
                  {imagePreview ? (
                    <>
                      <img src={imagePreview} alt="preview" style={{ maxHeight: 100, maxWidth: '100%', borderRadius: 4, objectFit: 'cover' }} />
                      <button type="button" onClick={e => { e.stopPropagation(); setImage(null); setImagePreview(null); }} style={{ position: 'absolute', top: 4, right: 4, background: 'var(--danger)', border: 'none', borderRadius: '50%', color: 'white', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}>
                        <X size={12} />
                      </button>
                    </>
                  ) : (
                    <>
                      <Upload size={24} color="var(--text-muted)" />
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 'var(--space-2)' }}>JPG, PNG, WEBP · Max 5MB</div>
                    </>
                  )}
                  <input id="img-upload" type="file" accept=".jpg,.jpeg,.png,.webp,.gif" hidden onChange={handleImage} />
                </div>
                {errors.supporting_image && <span className="form-error">{errors.supporting_image}</span>}
              </div>

              <div className="form-group">
                <label className="form-label">Document</label>
                <div style={{ border: '2px dashed var(--border)', borderRadius: 'var(--radius-md)', padding: 'var(--space-4)', textAlign: 'center', cursor: 'pointer' }}
                  onClick={() => document.getElementById('att-upload').click()}>
                  {attachment ? (
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--success)', fontWeight: 500 }}>
                      ✓ {attachment.name.length > 20 ? attachment.name.slice(0, 20) + '…' : attachment.name}
                    </div>
                  ) : (
                    <>
                      <Upload size={24} color="var(--text-muted)" />
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 'var(--space-2)' }}>PDF, DOCX, TXT, ZIP · Max 5MB</div>
                    </>
                  )}
                  <input id="att-upload" type="file" accept=".pdf,.docx,.txt,.zip,.png,.jpg,.jpeg,.csv,.xlsx" hidden onChange={handleAttachment} />
                </div>
                {errors.supporting_attachment && <span className="form-error">{errors.supporting_attachment}</span>}
              </div>
            </div>
          </div>

          <div style={{ marginTop: 'var(--space-4)', display: 'flex', gap: 'var(--space-3)' }}>
            <button type="submit" className="btn btn-primary btn-lg" disabled={loading}>
              {loading ? 'Submitting…' : 'Submit Request'}
            </button>
            <button type="button" className="btn btn-secondary btn-lg" onClick={() => navigate(-1)}>Cancel</button>
          </div>
        </form>

        {/* Right panel: KB suggestions + tips */}
        <div>
          {showKb && kbSuggestions.length > 0 && (
            <div className="card" style={{ marginBottom: 'var(--space-4)', borderColor: 'var(--olive)', borderLeftWidth: 3 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)' }}>
                <Lightbulb size={15} color="var(--olive)" />
                <span style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--olive)' }}>Existing Solutions Found</span>
              </div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
                These articles may resolve your issue without submitting a request.
              </p>
              {kbSuggestions.map(art => (
                <div key={art.id} style={{ padding: 'var(--space-3)', background: 'var(--bg)', borderRadius: 'var(--radius-md)', marginBottom: 'var(--space-2)', cursor: 'pointer' }}
                  onClick={() => navigate(`/knowledge/${art.id}`)}>
                  <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 2 }}>{art.title}</div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{art.category.name}</div>
                </div>
              ))}
            </div>
          )}

          <div className="card" style={{ background: 'var(--surface-alt)' }}>
            <div className="card-title" style={{ marginBottom: 'var(--space-4)' }}>Submission Tips</div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.9 }}>
              <div>• Be specific about the location.</div>
              <div>• Include when the issue started.</div>
              <div>• Attach a photo if possible.</div>
              <div>• Select the correct category for faster routing.</div>
              <div>• Choose severity honestly — Critical raises immediate alerts.</div>
            </div>
          </div>

          <div className="card" style={{ marginTop: 'var(--space-4)', background: 'var(--accent-bg)', borderColor: 'var(--accent)' }}>
            <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--accent)', marginBottom: 'var(--space-2)' }}>SLA COMMITMENT</div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 2 }}>
              <div>Critical — resolved within <strong>4 hours</strong></div>
              <div>High — resolved within <strong>12 hours</strong></div>
              <div>Medium — resolved within <strong>24 hours</strong></div>
              <div>Low — resolved within <strong>72 hours</strong></div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
