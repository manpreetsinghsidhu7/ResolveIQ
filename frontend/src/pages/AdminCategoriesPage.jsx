import { useState, useEffect } from 'react';
import AppShell from '../components/AppShell';
import { categories as catApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { PlusCircle, Tag } from 'lucide-react';

export default function AdminCategoriesPage() {
  const { success, error: showError } = useToast();
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', default_priority: 'medium', icon: 'tag' });
  const [submitting, setSubmitting] = useState(false);

  const fetchCategories = () => {
    setLoading(true);
    catApi.list()
      .then(d => setList(d.categories || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await catApi.create(form);
      success('Category added.');
      setModalOpen(false);
      setForm({ name: '', description: '', default_priority: 'medium', icon: 'tag' });
      fetchCategories();
    } catch (err) {
      showError(err.message || 'Failed to add category.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell pageTitle="Category Management">
      <div className="page-header">
        <div>
          <h1 className="page-title">Category Management</h1>
          <p className="page-subtitle">Configure issue classification taxonomy and baseline default priorities.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setModalOpen(true)}>
          <PlusCircle size={15} /> Add Category
        </button>
      </div>

      <div className="card" style={{ padding: 0, maxWidth: 900 }}>
        {loading ? (
          <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading…</div>
        ) : (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Category Name</th>
                  <th>Description</th>
                  <th>Default Priority</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {list.map(c => (
                  <tr key={c.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                        <Tag size={14} color="var(--accent)" />
                        <span style={{ fontWeight: 600 }}>{c.name}</span>
                      </div>
                    </td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)' }}>{c.description || '—'}</td>
                    <td>
                      <span className={`badge priority-${c.default_priority}`}>{c.default_priority}</span>
                    </td>
                    <td>
                      <span className={`badge ${c.is_active ? 'badge-resolved' : 'badge-closed'}`}>
                        {c.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalOpen && (
        <div className="modal-overlay" onClick={() => setModalOpen(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Add Category</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>✕</button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Category Name <span className="required">*</span></label>
                  <input className="form-control" required value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="e.g. Laboratory Equipment" />
                </div>
                <div className="form-group">
                  <label className="form-label">Default Priority</label>
                  <select className="form-control" value={form.default_priority} onChange={e => setForm(f => ({ ...f, default_priority: e.target.value }))}>
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Description</label>
                  <textarea className="form-control" rows={2} value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} placeholder="Brief summary of what falls under this category…" />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? 'Creating…' : 'Create Category'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
