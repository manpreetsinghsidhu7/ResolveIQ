import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { incidents as incidentApi, categories as catApi, complaints as complaintApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { AlertTriangle, PlusCircle, CheckCircle, Search, Link as LinkIcon, Unlink, ExternalLink } from 'lucide-react';

export default function IncidentPage({ adminView = false }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { success, error: showError } = useToast();

  const [incidentsList, setIncidentsList] = useState([]);
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [categories, setCategories] = useState([]);

  // Create incident modal
  const [createModal, setCreateModal] = useState(false);
  const [createForm, setCreateForm] = useState({ title: '', category_id: '', description: '', location: '', severity: 'high' });
  const [createSubmitting, setCreateSubmitting] = useState(false);

  // Edit incident modal
  const [editModal, setEditModal] = useState(false);
  const [editForm, setEditForm] = useState({ title: '', status: '', severity: '', root_cause: '', preventive_action: '', description: '', location: '' });

  // Suggestions for linking
  const [suggestions, setSuggestions] = useState([]);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);

  const isAdmin = user?.is_admin || adminView;

  const fetchIncidents = useCallback(() => {
    setLoading(true);
    incidentApi.list({ search, page_size: 50 })
      .then(d => {
        setIncidentsList(d.incidents || []);
        if (d.incidents?.length > 0 && !id && !selectedIncident) {
          loadDetail(d.incidents[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [search, id]);

  const loadDetail = (incId) => {
    setDetailLoading(true);
    incidentApi.detail(incId)
      .then(d => {
        setSelectedIncident(d.incident);
        if (isAdmin) {
          loadSuggestions(incId);
        }
      })
      .catch(() => {})
      .finally(() => setDetailLoading(false));
  };

  const loadSuggestions = (incId) => {
    setLoadingSuggestions(true);
    incidentApi.suggest(incId)
      .then(d => setSuggestions(d.suggestions || []))
      .catch(() => {})
      .finally(() => setLoadingSuggestions(false));
  };

  useEffect(() => {
    fetchIncidents();
    catApi.list().then(d => setCategories(d.categories || [])).catch(() => {});
  }, [fetchIncidents]);

  useEffect(() => {
    if (id) {
      loadDetail(id);
    }
  }, [id]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreateSubmitting(true);
    try {
      const data = await incidentApi.create(createForm);
      success('Incident created successfully.');
      setCreateModal(false);
      setCreateForm({ title: '', category_id: '', description: '', location: '', severity: 'high' });
      fetchIncidents();
      loadDetail(data.incident.id);
    } catch (err) {
      showError(err.message || 'Failed to create incident.');
    } finally {
      setCreateSubmitting(false);
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    if (!selectedIncident) return;
    try {
      const data = await incidentApi.update(selectedIncident.id, editForm);
      success('Incident updated.');
      setEditModal(false);
      setSelectedIncident(data.incident);
      fetchIncidents();
    } catch (err) {
      showError(err.message || 'Failed to update incident.');
    }
  };

  const handleLinkComplaint = async (complaintId, action = 'link') => {
    if (!selectedIncident) return;
    try {
      const data = await incidentApi.link(selectedIncident.id, { complaint_id: complaintId, action });
      success(action === 'link' ? 'Complaint linked to incident.' : 'Complaint unlinked.');
      setSelectedIncident(data.incident);
      loadSuggestions(selectedIncident.id);
      fetchIncidents();
    } catch (err) {
      showError(err.message || 'Action failed.');
    }
  };

  const openEditModal = () => {
    if (!selectedIncident) return;
    setEditForm({
      title: selectedIncident.title,
      status: selectedIncident.status,
      severity: selectedIncident.severity,
      root_cause: selectedIncident.root_cause || '',
      preventive_action: selectedIncident.preventive_action || '',
      description: selectedIncident.description,
      location: selectedIncident.location,
    });
    setEditModal(true);
  };

  return (
    <AppShell pageTitle="Incident Center">
      <div className="page-header">
        <div>
          <h1 className="page-title">Incident Center</h1>
          <p className="page-subtitle">Centralized incident intelligence &amp; outage tracking across related requests.</p>
        </div>
        {isAdmin && (
          <button className="btn btn-primary" onClick={() => setCreateModal(true)}>
            <PlusCircle size={15} /> Declare Incident
          </button>
        )}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '340px 1fr', gap: 'var(--space-5)', alignItems: 'start' }}>
        {/* Left Column: Incidents List */}
        <div className="card" style={{ padding: 0 }}>
          <div style={{ padding: 'var(--space-3)', borderBottom: '1px solid var(--border)' }}>
            <div className="search-wrap" style={{ maxWidth: '100%' }}>
              <Search size={14} className="search-icon" />
              <input
                className="search-input"
                placeholder="Search incidents…"
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>
          </div>

          <div style={{ maxHeight: '72vh', overflowY: 'auto' }}>
            {loading ? (
              <div style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading…</div>
            ) : incidentsList.length === 0 ? (
              <div style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>No incidents reported.</div>
            ) : (
              incidentsList.map(inc => {
                const isSelected = selectedIncident?.id === inc.id;
                return (
                  <div
                    key={inc.id}
                    onClick={() => loadDetail(inc.id)}
                    style={{
                      padding: 'var(--space-4)',
                      borderBottom: '1px solid var(--border)',
                      cursor: 'pointer',
                      background: isSelected ? 'var(--surface-alt)' : 'transparent',
                      borderLeft: isSelected ? '3px solid var(--accent)' : '3px solid transparent'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                      <span className="ref-number" style={{ fontSize: 'var(--text-xs)' }}>{inc.incident_number}</span>
                      <span className={`badge badge-${inc.status}`}>{inc.status}</span>
                    </div>
                    <div style={{ fontWeight: 600, fontSize: 'var(--text-sm)', color: 'var(--text-primary)', marginBottom: 4 }}>{inc.title}</div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                      <span>{inc.location}</span>
                      <span>{inc.complaints_count} linked</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Selected Incident Detail */}
        <div>
          {detailLoading ? (
            <div className="card" style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading incident details…</div>
          ) : !selectedIncident ? (
            <div className="card" style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Select an incident from the list to view its details.</div>
          ) : (
            <div>
              <div className="card" style={{ marginBottom: 'var(--space-4)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 'var(--space-4)' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-1)' }}>
                      <span className="ref-number" style={{ fontSize: 'var(--text-sm)' }}>{selectedIncident.incident_number}</span>
                      <span className={`badge badge-${selectedIncident.status}`}>{selectedIncident.status}</span>
                      <span className={`badge priority-${selectedIncident.severity}`}>{selectedIncident.severity}</span>
                    </div>
                    <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 600, color: 'var(--text-primary)' }}>{selectedIncident.title}</h2>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
                      {selectedIncident.category?.name} · {selectedIncident.location}
                    </div>
                  </div>

                  {isAdmin && (
                    <button className="btn btn-secondary btn-sm" onClick={openEditModal}>
                      Edit Incident
                    </button>
                  )}
                </div>

                <div className="detail-panel-title">Underlying Problem &amp; Description</div>
                <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.6, marginBottom: 'var(--space-4)', whiteSpace: 'pre-wrap' }}>
                  {selectedIncident.description}
                </p>

                {selectedIncident.root_cause && (
                  <div style={{ background: 'var(--surface-alt)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', marginBottom: 'var(--space-3)' }}>
                    <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--accent)', textTransform: 'uppercase' }}>Root Cause</div>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', marginTop: 2 }}>{selectedIncident.root_cause}</div>
                  </div>
                )}

                {selectedIncident.preventive_action && (
                  <div style={{ background: 'var(--olive-bg)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)' }}>
                    <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--olive)', textTransform: 'uppercase' }}>Preventive Action</div>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', marginTop: 2 }}>{selectedIncident.preventive_action}</div>
                  </div>
                )}
              </div>

              {/* Linked Complaints Table */}
              <div className="card" style={{ padding: 0, marginBottom: 'var(--space-4)' }}>
                <div className="card-header" style={{ padding: 'var(--space-4) var(--space-5)', borderBottom: '1px solid var(--border)' }}>
                  <span className="card-title">Linked Complaints ({selectedIncident.complaints?.length || 0})</span>
                </div>

                {(!selectedIncident.complaints || selectedIncident.complaints.length === 0) ? (
                  <div style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>
                    No complaints linked to this incident yet.
                  </div>
                ) : (
                  <div className="data-table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Ref</th>
                          <th>Title</th>
                          <th>Status</th>
                          <th>Location</th>
                          <th>Submitted By</th>
                          {isAdmin && <th>Action</th>}
                        </tr>
                      </thead>
                      <tbody>
                        {selectedIncident.complaints.map(comp => (
                          <tr key={comp.id}>
                            <td>
                              <span className="ref-number" style={{ cursor: 'pointer' }} onClick={() => navigate(`/complaints/${comp.reference_number}`)}>
                                {comp.reference_number}
                              </span>
                            </td>
                            <td>{comp.title}</td>
                            <td><span className={`badge badge-${comp.status}`}>{comp.status}</span></td>
                            <td style={{ fontSize: 'var(--text-xs)' }}>{comp.location}</td>
                            <td style={{ fontSize: 'var(--text-xs)' }}>{comp.user_name}</td>
                            {isAdmin && (
                              <td>
                                <button className="btn btn-ghost btn-sm" style={{ color: 'var(--danger)' }} onClick={() => handleLinkComplaint(comp.id, 'unlink')}>
                                  <Unlink size={12} /> Unlink
                                </button>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* Related Complaint Suggestions (Admin only) */}
              {isAdmin && (
                <div className="card">
                  <div className="card-header">
                    <span className="card-title">Suggested Complaints for Grouping</span>
                  </div>
                  <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
                    Based on category and location overlap. Link related issues to manage and notify in bulk.
                  </p>

                  {loadingSuggestions ? (
                    <div style={{ color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>Finding matches…</div>
                  ) : suggestions.length === 0 ? (
                    <div style={{ color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>No unlinked matching complaints detected.</div>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                      {suggestions.map(s => (
                        <div key={s.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: 'var(--space-3)', background: 'var(--surface-alt)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)' }}>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                              <span className="ref-number">{s.reference_number}</span>
                              <span style={{ fontSize: 'var(--text-sm)', fontWeight: 500 }}>{s.title}</span>
                            </div>
                            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
                              {s.location} · Matched by: {s.match_reasons.join(', ')}
                            </div>
                          </div>
                          <button className="btn btn-secondary btn-sm" onClick={() => handleLinkComplaint(s.id, 'link')}>
                            <LinkIcon size={12} /> Link to Incident
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Create Incident Modal */}
      {createModal && (
        <div className="modal-overlay" onClick={() => setCreateModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Declare Common Incident</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setCreateModal(false)}>✕</button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Title <span className="required">*</span></label>
                  <input className="form-control" required value={createForm.title} onChange={e => setCreateForm(f => ({ ...f, title: e.target.value }))} placeholder="e.g. Network Switch Failure – Block B" />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
                  <div className="form-group">
                    <label className="form-label">Category <span className="required">*</span></label>
                    <select className="form-control" required value={createForm.category_id} onChange={e => setCreateForm(f => ({ ...f, category_id: e.target.value }))}>
                      <option value="">Select category…</option>
                      {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Severity</label>
                    <select className="form-control" value={createForm.severity} onChange={e => setCreateForm(f => ({ ...f, severity: e.target.value }))}>
                      <option value="critical">Critical</option>
                      <option value="high">High</option>
                      <option value="medium">Medium</option>
                      <option value="low">Low</option>
                    </select>
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">Affected Location <span className="required">*</span></label>
                  <input className="form-control" required value={createForm.location} onChange={e => setCreateForm(f => ({ ...f, location: e.target.value }))} placeholder="e.g. Block B, All Floors" />
                </div>
                <div className="form-group">
                  <label className="form-label">Description <span className="required">*</span></label>
                  <textarea className="form-control" rows={3} required value={createForm.description} onChange={e => setCreateForm(f => ({ ...f, description: e.target.value }))} placeholder="Describe the operational incident…" />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setCreateModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={createSubmitting}>
                  {createSubmitting ? 'Creating…' : 'Create Incident'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Incident Modal */}
      {editModal && (
        <div className="modal-overlay" onClick={() => setEditModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Update Incident Details</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setEditModal(false)}>✕</button>
            </div>
            <form onSubmit={handleUpdate}>
              <div className="modal-body">
                <div className="form-group">
                  <label className="form-label">Title</label>
                  <input className="form-control" value={editForm.title} onChange={e => setEditForm(f => ({ ...f, title: e.target.value }))} />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
                  <div className="form-group">
                    <label className="form-label">Status</label>
                    <select className="form-control" value={editForm.status} onChange={e => setEditForm(f => ({ ...f, status: e.target.value }))}>
                      <option value="investigating">Investigating</option>
                      <option value="identified">Identified</option>
                      <option value="monitoring">Monitoring</option>
                      <option value="resolved">Resolved</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Severity</label>
                    <select className="form-control" value={editForm.severity} onChange={e => setEditForm(f => ({ ...f, severity: e.target.value }))}>
                      <option value="critical">Critical</option>
                      <option value="high">High</option>
                      <option value="medium">Medium</option>
                      <option value="low">Low</option>
                    </select>
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">Root Cause</label>
                  <textarea className="form-control" rows={2} value={editForm.root_cause} onChange={e => setEditForm(f => ({ ...f, root_cause: e.target.value }))} placeholder="Explain the root cause identified…" />
                </div>
                <div className="form-group">
                  <label className="form-label">Preventive Action</label>
                  <textarea className="form-control" rows={2} value={editForm.preventive_action} onChange={e => setEditForm(f => ({ ...f, preventive_action: e.target.value }))} placeholder="Actions taken to prevent recurrence…" />
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setEditModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
