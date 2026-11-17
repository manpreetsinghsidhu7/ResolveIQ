import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { knowledge as kbApi, categories as catApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { BookOpen, PlusCircle, Search, Eye, ArrowLeft, Trash2, Edit } from 'lucide-react';

export default function KnowledgePage({ adminView = false }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { success, error: showError } = useToast();

  const [articles, setArticles] = useState([]);
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [categories, setCategories] = useState([]);

  // Create/Edit modal
  const [modalOpen, setModalOpen] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [form, setForm] = useState({ title: '', category_id: '', problem_description: '', root_cause: '', resolution_steps: '', preventive_recommendations: '', is_published: true });

  const isAdmin = user?.is_admin || adminView;

  const fetchArticles = useCallback(() => {
    setLoading(true);
    const params = { page_size: 50 };
    if (search) params.search = search;
    if (categoryFilter) params.category = categoryFilter;

    kbApi.list(params)
      .then(d => {
        setArticles(d.articles || []);
        if (id) {
          loadArticle(id);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [search, categoryFilter, id]);

  const loadArticle = (artId) => {
    kbApi.detail(artId)
      .then(d => setSelectedArticle(d.article))
      .catch(() => {});
  };

  useEffect(() => {
    fetchArticles();
    catApi.list().then(d => setCategories(d.categories || [])).catch(() => {});
  }, [fetchArticles]);

  useEffect(() => {
    if (id) {
      loadArticle(id);
    } else {
      setSelectedArticle(null);
    }
  }, [id]);

  const handleOpenCreate = () => {
    setIsEditing(false);
    setForm({ title: '', category_id: categories[0]?.id || '', problem_description: '', root_cause: '', resolution_steps: '', preventive_recommendations: '', is_published: true });
    setModalOpen(true);
  };

  const handleOpenEdit = () => {
    if (!selectedArticle) return;
    setIsEditing(true);
    setForm({
      title: selectedArticle.title,
      category_id: selectedArticle.category?.id || '',
      problem_description: selectedArticle.problem_description,
      root_cause: selectedArticle.root_cause,
      resolution_steps: selectedArticle.resolution_steps,
      preventive_recommendations: selectedArticle.preventive_recommendations || '',
      is_published: selectedArticle.is_published,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      if (isEditing && selectedArticle) {
        const d = await kbApi.update(selectedArticle.id, form);
        success('Article updated.');
        setSelectedArticle(d.article);
      } else {
        const d = await kbApi.create(form);
        success('Article created.');
        setSelectedArticle(d.article);
      }
      setModalOpen(false);
      fetchArticles();
    } catch (err) {
      showError(err.message || 'Operation failed.');
    }
  };

  const handleDelete = async () => {
    if (!selectedArticle || !window.confirm('Delete this knowledge article?')) return;
    try {
      await kbApi.delete(selectedArticle.id);
      success('Article removed.');
      setSelectedArticle(null);
      navigate('/knowledge');
      fetchArticles();
    } catch (err) {
      showError(err.message || 'Failed to delete.');
    }
  };

  return (
    <AppShell pageTitle="Knowledge Base">
      <div className="page-header">
        <div>
          <h1 className="page-title">Knowledge Base</h1>
          <p className="page-subtitle">Verified resolutions, root cause guides, and preventive procedures.</p>
        </div>
        {isAdmin && (
          <button className="btn btn-primary" onClick={handleOpenCreate}>
            <PlusCircle size={15} /> New Article
          </button>
        )}
      </div>

      {selectedArticle ? (
        /* Single Article View */
        <div>
          <button className="btn btn-ghost btn-sm" style={{ marginBottom: 'var(--space-4)' }} onClick={() => { setSelectedArticle(null); navigate('/knowledge'); }}>
            <ArrowLeft size={14} /> Back to Articles
          </button>

          <div className="card" style={{ maxWidth: 880 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 'var(--space-4)' }}>
              <div>
                <span className="badge" style={{ background: 'var(--accent-bg)', color: 'var(--accent)', marginBottom: 'var(--space-2)' }}>
                  {selectedArticle.category?.name}
                </span>
                <h1 style={{ fontSize: 'var(--text-2xl)', fontWeight: 600, color: 'var(--text-primary)', marginTop: 4 }}>
                  {selectedArticle.title}
                </h1>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>
                  Author: {selectedArticle.author} · {selectedArticle.views_count} views
                </div>
              </div>

              {isAdmin && (
                <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                  <button className="btn btn-secondary btn-sm" onClick={handleOpenEdit}>
                    <Edit size={13} /> Edit
                  </button>
                  <button className="btn btn-ghost btn-sm" style={{ color: 'var(--danger)' }} onClick={handleDelete}>
                    <Trash2 size={13} /> Delete
                  </button>
                </div>
              )}
            </div>

            <hr className="divider" />

            <div style={{ marginBottom: 'var(--space-5)' }}>
              <div className="detail-panel-title">Problem Description</div>
              <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.75, color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                {selectedArticle.problem_description}
              </p>
            </div>

            <div style={{ marginBottom: 'var(--space-5)' }}>
              <div className="detail-panel-title">Root Cause</div>
              <div style={{ background: 'var(--surface-alt)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)' }}>
                <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.7, color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                  {selectedArticle.root_cause}
                </p>
              </div>
            </div>

            <div style={{ marginBottom: 'var(--space-5)' }}>
              <div className="detail-panel-title">Resolution Steps</div>
              <div style={{ background: 'var(--bg)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)' }}>
                <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.8, color: 'var(--text-primary)', whiteSpace: 'pre-wrap', fontFamily: 'var(--font-sans)' }}>
                  {selectedArticle.resolution_steps}
                </p>
              </div>
            </div>

            {selectedArticle.preventive_recommendations && (
              <div>
                <div className="detail-panel-title">Preventive Recommendations</div>
                <div style={{ background: 'var(--olive-bg)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)' }}>
                  <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.7, color: 'var(--olive)', whiteSpace: 'pre-wrap' }}>
                    {selectedArticle.preventive_recommendations}
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Articles Grid/List View */
        <div>
          <div className="filters-bar">
            <div className="search-wrap">
              <Search size={14} className="search-icon" />
              <input
                className="search-input"
                placeholder="Search troubleshooting guides…"
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>

            <select className="filter-select" value={categoryFilter} onChange={e => setCategoryFilter(e.target.value)}>
              <option value="">All Categories</option>
              {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>

          {loading ? (
            <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading…</div>
          ) : articles.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon"><BookOpen size={24} /></div>
              <div className="empty-state-title">No articles found</div>
              <div className="empty-state-text">Check back later or search for different terms.</div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 'var(--space-4)' }}>
              {articles.map(art => (
                <div
                  key={art.id}
                  className="card"
                  style={{ cursor: 'pointer', transition: 'border-color 0.15s' }}
                  onClick={() => { setSelectedArticle(art); navigate(`/knowledge/${art.id}`); }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-2)' }}>
                    <span className="badge" style={{ background: 'var(--bg)', color: 'var(--text-secondary)' }}>
                      {art.category?.name}
                    </span>
                    <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: 3 }}>
                      <Eye size={12} /> {art.views_count}
                    </span>
                  </div>
                  <h3 style={{ fontSize: 'var(--text-md)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 'var(--space-2)' }}>
                    {art.title}
                  </h3>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                    Author: {art.author}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Create / Edit Article Modal */}
      {modalOpen && (
        <div className="modal-overlay" onClick={() => setModalOpen(false)}>
          <div className="modal" style={{ maxWidth: 640 }} onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">{isEditing ? 'Edit Article' : 'New Knowledge Article'}</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>✕</button>
            </div>
            <form onSubmit={handleSave}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Title <span className="required">*</span></label>
                  <input className="form-control" required value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} placeholder="e.g. Resolving Wi-Fi Disconnections in Lab 4" />
                </div>
                <div className="form-group">
                  <label className="form-label">Category <span className="required">*</span></label>
                  <select className="form-control" required value={form.category_id} onChange={e => setForm(f => ({ ...f, category_id: e.target.value }))}>
                    <option value="">Select category…</option>
                    {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Problem Description <span className="required">*</span></label>
                  <textarea className="form-control" rows={3} required value={form.problem_description} onChange={e => setForm(f => ({ ...f, problem_description: e.target.value }))} placeholder="Symptoms, observed failures, and scope…" />
                </div>
                <div className="form-group">
                  <label className="form-label">Root Cause <span className="required">*</span></label>
                  <textarea className="form-control" rows={2} required value={form.root_cause} onChange={e => setForm(f => ({ ...f, root_cause: e.target.value }))} placeholder="What actually caused this issue…" />
                </div>
                <div className="form-group">
                  <label className="form-label">Resolution Steps <span className="required">*</span></label>
                  <textarea className="form-control" rows={4} required value={form.resolution_steps} onChange={e => setForm(f => ({ ...f, resolution_steps: e.target.value }))} placeholder="Step 1: …&#10;Step 2: …" />
                </div>
                <div className="form-group">
                  <label className="form-label">Preventive Recommendations</label>
                  <textarea className="form-control" rows={2} value={form.preventive_recommendations} onChange={e => setForm(f => ({ ...f, preventive_recommendations: e.target.value }))} placeholder="Recommended future preventive actions…" />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">{isEditing ? 'Save Article' : 'Publish Article'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
