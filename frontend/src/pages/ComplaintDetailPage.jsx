import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { complaints as complaintApi, auth as authApi, notifications as notifApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { AlertCircle, CheckCircle, Clock, User, Paperclip, Image, ArrowLeft, ExternalLink } from 'lucide-react';

function StatusBadge({ status }) {
  const labels = { submitted: 'Submitted', under_review: 'Under Review', assigned: 'Assigned', in_progress: 'In Progress', resolved: 'Resolved', closed: 'Closed', reopened: 'Reopened', rejected: 'Rejected', cancelled: 'Cancelled' };
  return <span className={`badge badge-${status}`} style={{ fontSize: 'var(--text-sm)', padding: '4px 12px' }}>{labels[status] || status}</span>;
}

function PriorityBadge({ priority }) {
  return <span className={`badge priority-${priority}`}>{priority?.charAt(0).toUpperCase() + priority?.slice(1)}</span>;
}

function formatDate(iso) {
  if (!iso) return '—';
  return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(iso));
}

function TimelineItem({ act }) {
  const colorMap = {
    'Submitted': 'active',
    'Status: Resolved': 'success',
    'Resolution Confirmed': 'success',
    'Resolution Rejected – Reopened': 'warning',
    'Cancelled': 'danger',
    'Rejected': 'danger',
  };
  const dotClass = colorMap[act.action] || '';
  return (
    <div className="timeline-item">
      <div className={`timeline-dot ${dotClass}`} />
      <div className="timeline-content">
        <div className="timeline-action">{act.action}</div>
        <div className="timeline-desc">{act.description}</div>
        <div className="timeline-meta">
          {act.actor_name} · {new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(act.timestamp))}
        </div>
      </div>
    </div>
  );
}

function SlaBar({ sla_deadline, is_overdue, status }) {
  if (!sla_deadline) return null;
  const done = ['resolved', 'closed', 'cancelled', 'rejected'].includes(status);
  if (done) return null;
  const now = Date.now();
  const deadline = new Date(sla_deadline).getTime();
  const remaining = deadline - now;

  const hrs = Math.floor(Math.abs(remaining) / 3600000);
  const mins = Math.floor((Math.abs(remaining) % 3600000) / 60000);
  const label = is_overdue ? `${hrs}h ${mins}m overdue` : `${hrs}h ${mins}m remaining`;
  const color = is_overdue ? 'var(--danger)' : remaining < 4 * 3600000 ? 'var(--warning)' : 'var(--success)';

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
      <Clock size={14} color={color} />
      <span style={{ fontSize: 'var(--text-sm)', color, fontWeight: 600 }}>{label}</span>
    </div>
  );
}

export default function ComplaintDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { success, error: showError } = useToast();

  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(true);
  const [staffList, setStaffList] = useState([]);

  // Admin action state
  const [statusModal, setStatusModal] = useState(false);
  const [newStatus, setNewStatus] = useState('');
  const [statusNotes, setStatusNotes] = useState('');
  const [resolutionNotes, setResolutionNotes] = useState('');
  const [rootCause, setRootCause] = useState('');
  const [rejReason, setRejReason] = useState('');
  const [assignModal, setAssignModal] = useState(false);
  const [selectedStaff, setSelectedStaff] = useState('');
  const [priorityModal, setPriorityModal] = useState(false);
  const [newPriority, setNewPriority] = useState('');
  const [priorityReason, setPriorityReason] = useState('');

  // User action state
  const [cancelModal, setCancelModal] = useState(false);
  const [cancelReason, setCancelReason] = useState('');
  const [verifyModal, setVerifyModal] = useState(false);
  const [rejectResReason, setRejectResReason] = useState('');
  const [feedbackModal, setFeedbackModal] = useState(false);
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [feedbackComments, setFeedbackComments] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const isAdmin = user?.is_admin;
  const isOwner = complaint?.user?.id === user?.id;

  useEffect(() => {
    setLoading(true);
    complaintApi.detail(id)
      .then(d => setComplaint(d.complaint))
      .catch(() => navigate('/my-complaints', { replace: true }))
      .finally(() => setLoading(false));
  }, [id, navigate]);

  useEffect(() => {
    if (isAdmin) {
      authApi.listUsers({ role: 'staff' }).then(d => setStaffList(d.users)).catch(() => {});
      authApi.listUsers({ role: 'admin' }).then(d => setStaffList(prev => [...prev, ...d.users])).catch(() => {});
    }
  }, [isAdmin]);

  const refresh = () => {
    complaintApi.detail(id).then(d => setComplaint(d.complaint)).catch(() => {});
  };

  const doStatusUpdate = async () => {
    setSubmitting(true);
    try {
      await complaintApi.updateStatus(id, { status: newStatus, notes: statusNotes, resolution_notes: resolutionNotes, root_cause: rootCause, rejection_reason: rejReason });
      success(`Status updated to "${newStatus.replace(/_/g, ' ')}"`);
      setStatusModal(false);
      setStatusNotes(''); setResolutionNotes(''); setRootCause(''); setRejReason('');
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  const doAssign = async () => {
    setSubmitting(true);
    try {
      await complaintApi.assign(id, { staff_id: selectedStaff || null });
      success(selectedStaff ? 'Staff assigned.' : 'Assignment removed.');
      setAssignModal(false);
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  const doOverridePriority = async () => {
    if (!priorityReason.trim()) { showError('Please provide a justification reason.'); return; }
    setSubmitting(true);
    try {
      await complaintApi.overridePriority(id, { priority: newPriority, reason: priorityReason });
      success('Priority overridden.');
      setPriorityModal(false);
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  const doCancel = async () => {
    setSubmitting(true);
    try {
      await complaintApi.cancel(id, { reason: cancelReason });
      success('Complaint cancelled.');
      setCancelModal(false);
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  const doVerify = async (action) => {
    if (action === 'reject' && !rejectResReason.trim()) { showError('Please provide a reason for rejection.'); return; }
    setSubmitting(true);
    try {
      await notifApi.verify(id, { action, reason: rejectResReason });
      success(action === 'confirm' ? 'Resolution confirmed. Complaint closed.' : 'Resolution rejected. Complaint reopened.');
      setVerifyModal(false);
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  const doFeedback = async () => {
    setSubmitting(true);
    try {
      await notifApi.feedback(id, { rating: feedbackRating, comments: feedbackComments });
      success('Thank you for your feedback!');
      setFeedbackModal(false);
      refresh();
    } catch (ex) { showError(ex.message); } finally { setSubmitting(false); }
  };

  if (loading) {
    return (
      <AppShell pageTitle="Complaint">
        <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading…</div>
      </AppShell>
    );
  }

  if (!complaint) return null;

  const c = complaint;
  const canCancel = isOwner && ['submitted', 'under_review'].includes(c.status);
  const canVerify = isOwner && c.status === 'resolved';
  const canFeedback = isOwner && ['closed', 'resolved'].includes(c.status) && !c.feedback;

  const ADMIN_STATUSES = ['under_review', 'assigned', 'in_progress', 'resolved', 'closed', 'rejected'];

  return (
    <AppShell pageTitle={c.reference_number}>
      {/* Page Header */}
      <div className="page-header">
        <div>
          <button className="btn btn-ghost btn-sm" onClick={() => navigate(-1)} style={{ marginBottom: 'var(--space-2)' }}>
            <ArrowLeft size={14} /> Back
          </button>
          <h1 style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-xl)', fontWeight: 400 }}>{c.title}</h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
            <span className="ref-number" style={{ fontSize: 'var(--text-sm)' }}>{c.reference_number}</span>
            <StatusBadge status={c.status} />
            <PriorityBadge priority={c.priority} />
            {c.is_overdue && <span className="overdue-tag"><AlertCircle size={10} /> Overdue</span>}
          </div>
        </div>

        <div style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          {canCancel && <button className="btn btn-secondary" onClick={() => setCancelModal(true)}>Cancel Request</button>}
          {canVerify && <button className="btn btn-success" onClick={() => setVerifyModal(true)}><CheckCircle size={14} /> Verify Resolution</button>}
          {canFeedback && <button className="btn btn-secondary" onClick={() => setFeedbackModal(true)}>Rate Resolution</button>}
        </div>
      </div>

      <div className="detail-layout">
        {/* LEFT COLUMN */}
        <div>
          {/* Main info */}
          <div className="detail-panel">
            <div className="detail-panel-title">Complaint Information</div>
            <div className="detail-row">
              <div className="detail-label">Category</div>
              <div className="detail-value">{c.category?.name}</div>
            </div>
            <div className="detail-row">
              <div className="detail-label">Location</div>
              <div className="detail-value">{c.location}</div>
            </div>
            <div className="detail-row">
              <div className="detail-label">Submitted by</div>
              <div className="detail-value">{c.user?.full_name} <span style={{ color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }}>({c.user?.email})</span></div>
            </div>
            <div className="detail-row">
              <div className="detail-label">Submitted</div>
              <div className="detail-value">{formatDate(c.created_at)}</div>
            </div>
            {c.incident_number && (
              <div className="detail-row">
                <div className="detail-label">Incident</div>
                <div className="detail-value">
                  <button className="btn btn-ghost btn-sm" onClick={() => navigate(`/incidents/${c.incident_id}`)}>
                    <ExternalLink size={12} /> {c.incident_number}: {c.incident_title}
                  </button>
                </div>
              </div>
            )}

            <hr className="divider" />
            <div className="detail-panel-title">Description</div>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', lineHeight: 1.75, whiteSpace: 'pre-wrap' }}>{c.description}</p>

            {c.root_cause && (
              <>
                <hr className="divider" />
                <div className="detail-panel-title">Root Cause</div>
                <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.75 }}>{c.root_cause}</p>
              </>
            )}

            {c.resolution_notes && (
              <>
                <hr className="divider" />
                <div className="detail-panel-title">Resolution Notes</div>
                <p style={{ fontSize: 'var(--text-sm)', lineHeight: 1.75 }}>{c.resolution_notes}</p>
              </>
            )}

            {c.resolution_rejected_reason && (
              <div style={{ marginTop: 'var(--space-4)', background: 'var(--warn-bg)', border: '1px solid var(--warning)', borderRadius: 'var(--radius-md)', padding: 'var(--space-3)' }}>
                <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--warning)', marginBottom: 4 }}>RESOLUTION REJECTED</div>
                <div style={{ fontSize: 'var(--text-sm)' }}>{c.resolution_rejected_reason}</div>
              </div>
            )}
          </div>

          {/* Attachments */}
          {(c.has_image || c.has_attachment) && (
            <div className="detail-panel">
              <div className="detail-panel-title">Attachments</div>
              <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
                {c.has_image && (
                  <a href={c.image_url} target="_blank" rel="noreferrer" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', padding: 'var(--space-2) var(--space-3)', background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-primary)' }}>
                    <Image size={14} /> View Image
                  </a>
                )}
                {c.has_attachment && (
                  <a href={c.attachment_url} target="_blank" rel="noreferrer" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', padding: 'var(--space-2) var(--space-3)', background: 'var(--bg)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-primary)' }}>
                    <Paperclip size={14} /> Download Attachment
                  </a>
                )}
              </div>
            </div>
          )}

          {/* Activity Timeline */}
          <div className="detail-panel">
            <div className="detail-panel-title">Activity Timeline</div>
            {c.activities?.length > 0 ? (
              <div className="timeline">
                {[...c.activities].reverse().map(act => <TimelineItem key={act.id} act={act} />)}
              </div>
            ) : (
              <div style={{ color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>No activity recorded.</div>
            )}
          </div>

          {/* Feedback */}
          {c.feedback && (
            <div className="detail-panel" style={{ borderColor: 'var(--success)' }}>
              <div className="detail-panel-title">User Feedback</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
                <div style={{ display: 'flex', gap: 2 }}>
                  {[1,2,3,4,5].map(s => (
                    <span key={s} style={{ color: s <= c.feedback.rating ? '#d4a017' : 'var(--border)', fontSize: 20 }}>★</span>
                  ))}
                </div>
                <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{c.feedback.rating}/5</span>
              </div>
              {c.feedback.comments && <p style={{ marginTop: 'var(--space-2)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>{c.feedback.comments}</p>}
            </div>
          )}
        </div>

        {/* RIGHT COLUMN */}
        <div>
          <div className="detail-panel">
            <div className="detail-panel-title">Status & Priority</div>
            <div style={{ marginBottom: 'var(--space-3)' }}><StatusBadge status={c.status} /></div>
            <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
              <PriorityBadge priority={c.priority} />
              <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>Priority</span>
            </div>
            {c.priority_override_reason && (
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', background: 'var(--bg)', padding: 'var(--space-2)', borderRadius: 'var(--radius-sm)', marginBottom: 'var(--space-3)' }}>
                <strong>Override:</strong> {c.priority_override_reason}
              </div>
            )}

            <div style={{ marginTop: 'var(--space-3)' }}>
              <SlaBar sla_deadline={c.sla_deadline} is_overdue={c.is_overdue} status={c.status} />
              {c.sla_deadline && (
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>
                  Deadline: {formatDate(c.sla_deadline)}
                </div>
              )}
            </div>
          </div>

          <div className="detail-panel">
            <div className="detail-panel-title">Assignment</div>
            {c.assigned_to ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <div className="user-avatar" style={{ width: 32, height: 32, fontSize: 'var(--text-xs)', background: 'var(--olive)' }}>
                  {(c.assigned_to.first_name?.[0] || c.assigned_to.username[0]).toUpperCase()}
                </div>
                <div>
                  <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{c.assigned_to.full_name}</div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>{c.assigned_to.department || 'Staff'}</div>
                </div>
              </div>
            ) : (
              <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>Unassigned</div>
            )}
          </div>

          {/* Admin actions */}
          {isAdmin && (
            <div className="detail-panel">
              <div className="detail-panel-title">Admin Actions</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                <button className="btn btn-primary" style={{ justifyContent: 'center' }} onClick={() => { setNewStatus(''); setStatusModal(true); }}>
                  Update Status
                </button>
                <button className="btn btn-secondary" style={{ justifyContent: 'center' }} onClick={() => setAssignModal(true)}>
                  Assign Staff
                </button>
                <button className="btn btn-secondary" style={{ justifyContent: 'center' }} onClick={() => { setNewPriority(c.priority); setPriorityModal(true); }}>
                  Override Priority
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ─── MODALS ─── */}

      {/* Status Update Modal */}
      {statusModal && (
        <div className="modal-overlay" onClick={() => setStatusModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Update Status</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setStatusModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">New Status</label>
                <select className="form-control" value={newStatus} onChange={e => setNewStatus(e.target.value)}>
                  <option value="">Select status…</option>
                  {ADMIN_STATUSES.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</option>)}
                </select>
              </div>
              {newStatus === 'resolved' && (
                <>
                  <div className="form-group">
                    <label className="form-label">Root Cause <span className="required">*</span></label>
                    <textarea className="form-control" rows={2} value={rootCause} onChange={e => setRootCause(e.target.value)} placeholder="Identified root cause…" />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Resolution Notes</label>
                    <textarea className="form-control" rows={3} value={resolutionNotes} onChange={e => setResolutionNotes(e.target.value)} placeholder="What was done to resolve this…" />
                  </div>
                </>
              )}
              {newStatus === 'rejected' && (
                <div className="form-group">
                  <label className="form-label">Rejection Reason <span className="required">*</span></label>
                  <textarea className="form-control" rows={2} value={rejReason} onChange={e => setRejReason(e.target.value)} placeholder="Why is this complaint being rejected…" />
                </div>
              )}
              <div className="form-group">
                <label className="form-label">Internal Notes</label>
                <textarea className="form-control" rows={2} value={statusNotes} onChange={e => setStatusNotes(e.target.value)} placeholder="Optional internal note…" />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setStatusModal(false)}>Cancel</button>
              <button className="btn btn-primary" disabled={!newStatus || submitting} onClick={doStatusUpdate}>
                {submitting ? 'Saving…' : 'Update'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Assign Modal */}
      {assignModal && (
        <div className="modal-overlay" onClick={() => setAssignModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Assign to Staff</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setAssignModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">Staff Member</label>
                <select className="form-control" value={selectedStaff} onChange={e => setSelectedStaff(e.target.value)}>
                  <option value="">— Unassign —</option>
                  {staffList.map(u => <option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
                </select>
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setAssignModal(false)}>Cancel</button>
              <button className="btn btn-primary" disabled={submitting} onClick={doAssign}>
                {submitting ? 'Saving…' : 'Assign'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Priority Override Modal */}
      {priorityModal && (
        <div className="modal-overlay" onClick={() => setPriorityModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Override Priority</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setPriorityModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">New Priority</label>
                <select className="form-control" value={newPriority} onChange={e => setNewPriority(e.target.value)}>
                  {['critical','high','medium','low'].map(p => <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Justification <span className="required">*</span></label>
                <textarea className="form-control" rows={3} value={priorityReason} onChange={e => setPriorityReason(e.target.value)} placeholder="Explain why priority is being changed…" />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setPriorityModal(false)}>Cancel</button>
              <button className="btn btn-primary" disabled={submitting} onClick={doOverridePriority}>
                {submitting ? 'Saving…' : 'Override'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Cancel Modal */}
      {cancelModal && (
        <div className="modal-overlay" onClick={() => setCancelModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Cancel Request</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setCancelModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--space-4)' }}>
                Are you sure you want to cancel this request? This action is not reversible.
              </p>
              <div className="form-group">
                <label className="form-label">Reason (optional)</label>
                <textarea className="form-control" rows={2} value={cancelReason} onChange={e => setCancelReason(e.target.value)} placeholder="Why are you cancelling this request?" />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setCancelModal(false)}>Keep Request</button>
              <button className="btn btn-danger" disabled={submitting} onClick={doCancel}>
                {submitting ? 'Cancelling…' : 'Cancel Request'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Resolution Verification Modal */}
      {verifyModal && (
        <div className="modal-overlay" onClick={() => setVerifyModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Verify Resolution</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setVerifyModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--space-5)' }}>
                Has the problem described in <strong>{c.reference_number}</strong> been fully resolved?
              </p>
              <div style={{ background: 'var(--bg)', borderRadius: 'var(--radius-md)', padding: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
                <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, marginBottom: 'var(--space-2)', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Resolution Notes</div>
                <p style={{ fontSize: 'var(--text-sm)' }}>{c.resolution_notes || 'No resolution notes provided.'}</p>
              </div>
              <div className="form-group">
                <label className="form-label">Reason for Rejection (if problem persists)</label>
                <textarea className="form-control" rows={2} value={rejectResReason} onChange={e => setRejectResReason(e.target.value)} placeholder="Describe what still needs to be fixed…" />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-danger" disabled={submitting} onClick={() => doVerify('reject')}>
                Problem Persists — Reopen
              </button>
              <button className="btn btn-success" disabled={submitting} onClick={() => doVerify('confirm')}>
                <CheckCircle size={14} /> Confirm Resolved
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Feedback Modal */}
      {feedbackModal && (
        <div className="modal-overlay" onClick={() => setFeedbackModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-title">Rate Resolution</span>
              <button className="btn btn-ghost btn-sm" onClick={() => setFeedbackModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--space-4)' }}>
                How satisfied are you with the resolution of <strong>{c.reference_number}</strong>?
              </p>
              <div style={{ display: 'flex', gap: 8, marginBottom: 'var(--space-4)', justifyContent: 'center' }}>
                {[1,2,3,4,5].map(s => (
                  <span key={s} style={{ fontSize: 36, cursor: 'pointer', color: s <= feedbackRating ? '#d4a017' : 'var(--border)' }}
                    onClick={() => setFeedbackRating(s)}>★</span>
                ))}
              </div>
              <div className="form-group">
                <label className="form-label">Comments (optional)</label>
                <textarea className="form-control" rows={3} value={feedbackComments} onChange={e => setFeedbackComments(e.target.value)} placeholder="Share your experience…" />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setFeedbackModal(false)}>Cancel</button>
              <button className="btn btn-primary" disabled={submitting} onClick={doFeedback}>
                {submitting ? 'Submitting…' : 'Submit Feedback'}
              </button>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
