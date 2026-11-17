import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { dashboard as dashApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Clock, AlertCircle, CheckCircle, FileText, ArrowRight, Zap } from 'lucide-react';

function StatusBadge({ status }) {
  const labels = { submitted: 'Submitted', under_review: 'Under Review', assigned: 'Assigned', in_progress: 'In Progress', resolved: 'Resolved', closed: 'Closed', reopened: 'Reopened', rejected: 'Rejected', cancelled: 'Cancelled' };
  return <span className={`badge badge-${status}`}>{labels[status] || status}</span>;
}

function PriorityBadge({ priority }) {
  return <span className={`badge priority-${priority}`} style={{ fontSize: '10px' }}>{priority}</span>;
}

function formatDate(iso) {
  if (!iso) return '—';
  return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(iso));
}

function timeAgo(iso) {
  if (!iso) return '';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return 'Just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function SlaIndicator({ sla_deadline, is_overdue, status }) {
  if (!sla_deadline || ['resolved', 'closed', 'cancelled', 'rejected'].includes(status)) return null;
  const remaining = (new Date(sla_deadline).getTime() - Date.now()) / 1000;
  if (is_overdue) {
    return <span className="overdue-tag"><AlertCircle size={10} /> Overdue</span>;
  }
  const hrs = Math.floor(remaining / 3600);
  const mins = Math.floor((remaining % 3600) / 60);
  if (hrs < 4) return <span style={{ fontSize: 'var(--text-xs)', color: 'var(--warning)' }}>⚠ {hrs}h {mins}m left</span>;
  return null;
}

export default function UserDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashApi.user()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const firstName = user?.first_name || user?.username || 'User';

  if (loading) {
    return (
      <AppShell pageTitle="Overview">
        <div className="page-header">
          <div>
            <div className="skeleton" style={{ width: 240, height: 28, marginBottom: 8 }} />
            <div className="skeleton" style={{ width: 160, height: 16 }} />
          </div>
        </div>
        <div className="stat-grid">
          {[1,2,3,4].map(i => <div key={i} className="stat-card"><div className="skeleton" style={{ height: 60 }} /></div>)}
        </div>
      </AppShell>
    );
  }

  const { summary = {}, recent_complaints = [], recent_activity = [] } = data || {};

  return (
    <AppShell pageTitle="Overview">
      {/* Page header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Good {new Date().getHours() < 12 ? 'morning' : 'afternoon'}, {firstName}.</h1>
          <p className="page-subtitle">{new Intl.DateTimeFormat('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date())}</p>
        </div>
        <button className="btn btn-primary" onClick={() => navigate('/submit')}>
          <FileText size={15} /> New Request
        </button>
      </div>

      {/* Stats */}
      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-label">Total</div>
          <div className="stat-value">{summary.total ?? 0}</div>
          <div className="stat-change">Requests submitted</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Pending</div>
          <div className="stat-value accent">{summary.pending ?? 0}</div>
          <div className="stat-change">Awaiting review</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">In Progress</div>
          <div className="stat-value warning">{summary.in_progress ?? 0}</div>
          <div className="stat-change">Being handled</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Resolved</div>
          <div className="stat-value success">{summary.resolved ?? 0}</div>
          <div className="stat-change">Successfully closed</div>
        </div>
        {summary.overdue > 0 && (
          <div className="stat-card" style={{ borderColor: 'var(--danger)', borderWidth: 2 }}>
            <div className="stat-label" style={{ color: 'var(--danger)' }}>Overdue</div>
            <div className="stat-value danger">{summary.overdue}</div>
            <div className="stat-change">Past SLA deadline</div>
          </div>
        )}
      </div>

      {/* Main grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 'var(--space-5)', alignItems: 'start' }}>
        {/* Recent complaints table */}
        <div className="card" style={{ padding: 0 }}>
          <div className="card-header" style={{ padding: 'var(--space-4) var(--space-5)', borderBottom: '1px solid var(--border)' }}>
            <span className="card-title">Recent Requests</span>
            <button className="btn btn-ghost btn-sm" onClick={() => navigate('/my-complaints')}>
              View all <ArrowRight size={13} />
            </button>
          </div>

          {recent_complaints.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon"><FileText size={24} /></div>
              <div className="empty-state-title">No requests yet</div>
              <div className="empty-state-text">Submit your first complaint to get started.</div>
              <button className="btn btn-primary" onClick={() => navigate('/submit')}>Submit Request</button>
            </div>
          ) : (
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Title</th>
                    <th>Status</th>
                    <th>Priority</th>
                    <th>Updated</th>
                    <th>SLA</th>
                  </tr>
                </thead>
                <tbody>
                  {recent_complaints.map(c => (
                    <tr key={c.id} onClick={() => navigate(`/complaints/${c.reference_number}`)}>
                      <td><span className="ref-number">{c.reference_number}</span></td>
                      <td style={{ maxWidth: 220 }}>
                        <div style={{ fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{c.title}</div>
                        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>{c.category?.name}</div>
                      </td>
                      <td><StatusBadge status={c.status} /></td>
                      <td><PriorityBadge priority={c.priority} /></td>
                      <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)' }}>{timeAgo(c.updated_at)}</td>
                      <td><SlaIndicator {...c} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Activity feed */}
        <div>
          <div className="card" style={{ padding: 0 }}>
            <div className="card-header" style={{ padding: 'var(--space-4) var(--space-5)', borderBottom: '1px solid var(--border)' }}>
              <span className="card-title">Recent Activity</span>
            </div>
            {recent_activity.length === 0 ? (
              <div style={{ padding: 'var(--space-5)', color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>No recent activity.</div>
            ) : (
              <div style={{ padding: 'var(--space-4) var(--space-5)' }}>
                <div className="timeline">
                  {recent_activity.map((act, i) => (
                    <div className="timeline-item" key={act.id}>
                      <div className={`timeline-dot ${i === 0 ? 'active' : ''}`} />
                      <div className="timeline-content" onClick={() => navigate(`/complaints/${act.complaint_ref}`)} style={{ cursor: 'pointer' }}>
                        <div className="timeline-action">{act.action}</div>
                        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--accent)', fontWeight: 600 }}>{act.complaint_ref}</div>
                        <div className="timeline-meta">{act.actor_name} · {timeAgo(act.timestamp)}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Unread notification nudge */}
          {summary.overdue > 0 && (
            <div style={{ marginTop: 'var(--space-4)', background: 'var(--danger-bg)', border: '1px solid #f5c5c5', borderRadius: 'var(--radius-md)', padding: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <AlertCircle size={18} color="var(--danger)" />
              <div>
                <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--danger)' }}>{summary.overdue} request{summary.overdue > 1 ? 's' : ''} overdue</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Past SLA resolution deadline.</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
