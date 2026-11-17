import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { notifications as notifApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { Bell, CheckCheck, Check } from 'lucide-react';

function timeAgo(iso) {
  if (!iso) return '';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return 'Just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export default function NotificationsPage() {
  const navigate = useNavigate();
  const { success, error: showError } = useToast();
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchNotifs = () => {
    setLoading(true);
    notifApi.list()
      .then(d => setList(d.notifications || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchNotifs();
  }, []);

  const handleMarkRead = async (id, e) => {
    e.stopPropagation();
    try {
      await notifApi.markRead(id);
      setList(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
    } catch (err) {
      showError(err.message);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await notifApi.markAllRead();
      setList(prev => prev.map(n => ({ ...n, is_read: true })));
      success('All marked as read.');
    } catch (err) {
      showError(err.message);
    }
  };

  const handleClick = (n) => {
    if (!n.is_read) {
      notifApi.markRead(n.id).catch(() => {});
    }
    if (n.complaint_ref) {
      navigate(`/complaints/${n.complaint_ref}`);
    } else if (n.incident_id) {
      navigate(`/incidents/${n.incident_id}`);
    }
  };

  return (
    <AppShell pageTitle="Notifications">
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications</h1>
          <p className="page-subtitle">Real-time status updates, SLA warnings, and resolution alerts.</p>
        </div>
        {list.some(n => !n.is_read) && (
          <button className="btn btn-secondary btn-sm" onClick={handleMarkAllRead}>
            <CheckCheck size={14} /> Mark all as read
          </button>
        )}
      </div>

      <div className="card" style={{ padding: 0, maxWidth: 760 }}>
        {loading ? (
          <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading…</div>
        ) : list.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon"><Bell size={24} /></div>
            <div className="empty-state-title">No notifications</div>
            <div className="empty-state-text">You're all caught up!</div>
          </div>
        ) : (
          <div>
            {list.map(n => (
              <div
                key={n.id}
                onClick={() => handleClick(n)}
                style={{
                  padding: 'var(--space-4) var(--space-5)',
                  borderBottom: '1px solid var(--border)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  background: n.is_read ? 'transparent' : 'var(--surface-alt)',
                  cursor: n.complaint_ref || n.incident_id ? 'pointer' : 'default',
                  borderLeft: n.is_read ? '3px solid transparent' : '3px solid var(--accent)'
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                    <span style={{ fontSize: 'var(--text-sm)', fontWeight: n.is_read ? 500 : 700, color: 'var(--text-primary)' }}>
                      {n.title}
                    </span>
                    {n.complaint_ref && (
                      <span className="ref-number" style={{ fontSize: '11px' }}>{n.complaint_ref}</span>
                    )}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: 2 }}>
                    {n.message}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>
                    {timeAgo(n.created_at)}
                  </div>
                </div>

                {!n.is_read && (
                  <button className="btn btn-ghost btn-sm" onClick={(e) => handleMarkRead(n.id, e)} title="Mark as read">
                    <Check size={14} />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
