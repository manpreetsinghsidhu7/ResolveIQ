import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { complaints as complaintApi, categories as catApi } from '../services/api';
import { Search, PlusCircle, ChevronUp, ChevronDown } from 'lucide-react';

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'submitted', label: 'Submitted' },
  { value: 'under_review', label: 'Under Review' },
  { value: 'assigned', label: 'Assigned' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'resolved', label: 'Resolved' },
  { value: 'closed', label: 'Closed' },
  { value: 'reopened', label: 'Reopened' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'cancelled', label: 'Cancelled' },
];

const PRIORITY_OPTIONS = [
  { value: '', label: 'All Priorities' },
  { value: 'critical', label: 'Critical' },
  { value: 'high', label: 'High' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low' },
];

function StatusBadge({ status }) {
  const labels = { submitted: 'Submitted', under_review: 'Under Review', assigned: 'Assigned', in_progress: 'In Progress', resolved: 'Resolved', closed: 'Closed', reopened: 'Reopened', rejected: 'Rejected', cancelled: 'Cancelled' };
  return <span className={`badge badge-${status}`}>{labels[status] || status}</span>;
}

function PriorityBadge({ priority }) {
  return <span className={`badge priority-${priority}`}>{priority?.charAt(0).toUpperCase() + priority?.slice(1)}</span>;
}

function timeAgo(iso) {
  if (!iso) return '—';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return 'Just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short' }).format(new Date(iso));
}

function SortIcon({ field, sortBy }) {
  const active = sortBy === field || sortBy === `-${field}`;
  const asc = sortBy === field;
  if (!active) return <ChevronUp size={12} style={{ opacity: 0.3 }} />;
  return asc ? <ChevronUp size={12} style={{ color: 'var(--accent)' }} /> : <ChevronDown size={12} style={{ color: 'var(--accent)' }} />;
}

export default function ComplaintListPage({ adminView = false }) {
  const navigate = useNavigate();
  const [complaints, setComplaints] = useState([]);
  const [pagination, setPagination] = useState({});
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({ status: '', priority: '', category: '' });
  const [sortBy, setSortBy] = useState('-created_at');
  const [page, setPage] = useState(1);

  const fetchData = useCallback(() => {
    setLoading(true);
    const params = { page, sort_by: sortBy, page_size: 15 };
    if (search) params.search = search;
    if (filters.status) params.status = filters.status;
    if (filters.priority) params.priority = filters.priority;
    if (filters.category) params.category = filters.category;
    if (!adminView) params.scope = 'my';

    complaintApi.list(params)
      .then(d => { setComplaints(d.complaints); setPagination(d.pagination); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [page, search, filters, sortBy, adminView]);

  useEffect(() => { fetchData(); }, [fetchData]);
  useEffect(() => { catApi.list().then(d => setCategories(d.categories)).catch(() => {}); }, []);

  const handleSearch = (e) => { setSearch(e.target.value); setPage(1); };
  const handleFilter = (key, val) => { setFilters(f => ({ ...f, [key]: val })); setPage(1); };
  const toggleSort = (field) => {
    setSortBy(prev => prev === field ? `-${field}` : prev === `-${field}` ? field : `-${field}`);
    setPage(1);
  };

  const title = adminView ? 'All Complaints' : 'My Requests';

  return (
    <AppShell pageTitle={title}>
      <div className="page-header">
        <div>
          <h1 className="page-title">{title}</h1>
          <p className="page-subtitle">
            {pagination.total_count !== undefined ? `${pagination.total_count} total requests` : 'Loading…'}
          </p>
        </div>
        {!adminView && (
          <button className="btn btn-primary" onClick={() => navigate('/submit')}>
            <PlusCircle size={15} /> New Request
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="filters-bar">
        <div className="search-wrap">
          <Search size={15} className="search-icon" />
          <input
            className="search-input"
            value={search}
            onChange={handleSearch}
            placeholder="Search reference, title, location…"
          />
        </div>

        <select className="filter-select" value={filters.status} onChange={e => handleFilter('status', e.target.value)}>
          {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        <select className="filter-select" value={filters.priority} onChange={e => handleFilter('priority', e.target.value)}>
          {PRIORITY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        <select className="filter-select" value={filters.category} onChange={e => handleFilter('category', e.target.value)}>
          <option value="">All Categories</option>
          {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>

        {(search || filters.status || filters.priority || filters.category) && (
          <button className="btn btn-ghost btn-sm" onClick={() => { setSearch(''); setFilters({ status: '', priority: '', category: '' }); setPage(1); }}>
            Clear filters
          </button>
        )}
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0 }}>
        <div className="data-table-wrap">
          {loading ? (
            <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>
              Loading…
            </div>
          ) : complaints.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-title">No complaints found</div>
              <div className="empty-state-text">Try adjusting your search filters, or submit a new request.</div>
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ cursor: 'pointer' }} onClick={() => toggleSort('reference_number')}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>REF ID <SortIcon field="reference_number" sortBy={sortBy} /></span>
                  </th>
                  <th>Title</th>
                  <th>Category</th>
                  <th style={{ cursor: 'pointer' }} onClick={() => toggleSort('status')}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>Status <SortIcon field="status" sortBy={sortBy} /></span>
                  </th>
                  <th style={{ cursor: 'pointer' }} onClick={() => toggleSort('priority')}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>Priority <SortIcon field="priority" sortBy={sortBy} /></span>
                  </th>
                  {adminView && <th>Assigned To</th>}
                  <th style={{ cursor: 'pointer' }} onClick={() => toggleSort('created_at')}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>Submitted <SortIcon field="created_at" sortBy={sortBy} /></span>
                  </th>
                  <th>Updated</th>
                  <th>SLA</th>
                </tr>
              </thead>
              <tbody>
                {complaints.map(c => (
                  <tr key={c.id} onClick={() => navigate(`/complaints/${c.reference_number}`)}>
                    <td><span className="ref-number">{c.reference_number}</span></td>
                    <td style={{ maxWidth: 220 }}>
                      <div style={{ fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 200 }}>{c.title}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>{c.location}</div>
                    </td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)', whiteSpace: 'nowrap' }}>{c.category?.name}</td>
                    <td><StatusBadge status={c.status} /></td>
                    <td><PriorityBadge priority={c.priority} /></td>
                    {adminView && <td style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{c.assigned_to?.full_name || '—'}</td>}
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)', whiteSpace: 'nowrap' }}>
                      {new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short' }).format(new Date(c.created_at))}
                    </td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)' }}>{timeAgo(c.updated_at)}</td>
                    <td>
                      {c.is_overdue && !['resolved','closed','cancelled','rejected'].includes(c.status) && (
                        <span className="overdue-tag">Overdue</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Pagination */}
        {pagination.num_pages > 1 && (
          <div style={{ padding: 'var(--space-4)', borderTop: '1px solid var(--border)' }}>
            <div className="pagination">
              <button className="page-btn" onClick={() => setPage(1)} disabled={page === 1}>«</button>
              <button className="page-btn" onClick={() => setPage(p => p - 1)} disabled={!pagination.has_previous}>‹</button>
              {Array.from({ length: pagination.num_pages }, (_, i) => i + 1)
                .filter(p => p === 1 || p === pagination.num_pages || Math.abs(p - page) <= 2)
                .map(p => (
                  <button key={p} className={`page-btn ${p === page ? 'active' : ''}`} onClick={() => setPage(p)}>{p}</button>
                ))}
              <button className="page-btn" onClick={() => setPage(p => p + 1)} disabled={!pagination.has_next}>›</button>
              <button className="page-btn" onClick={() => setPage(pagination.num_pages)} disabled={page === pagination.num_pages}>»</button>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
