import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { dashboard as dashApi } from '../services/api';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, PieChart, Pie, Cell, LineChart, Line } from 'recharts';
import { AlertCircle, Clock, CheckCircle2, AlertTriangle, Users, BookOpen } from 'lucide-react';

const PALETTE = ['#A34F36', '#65745C', '#B88735', '#4A74A8', '#53785D', '#8C6D62', '#7E8D85', '#D4A373'];

export default function AdminDashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashApi.admin()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <AppShell pageTitle="Administrative Dashboard">
        <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading analytics…</div>
      </AppShell>
    );
  }

  const { summary = {}, by_category = [], by_status = [], monthly_trend = [], recurring_problems = {} } = data || {};

  return (
    <AppShell pageTitle="Administrative Dashboard">
      <div className="page-header">
        <div>
          <h1 className="page-title">Operations &amp; Resolution Analytics</h1>
          <p className="page-subtitle">Centralized oversight of organizational complaints, SLA deadlines, and recurring problems.</p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          <button className="btn btn-secondary" onClick={() => navigate('/admin/incidents')}>
            <AlertTriangle size={14} /> Incidents ({summary.active_incidents || 0})
          </button>
          <button className="btn btn-primary" onClick={() => navigate('/admin/complaints')}>
            View All Complaints
          </button>
        </div>
      </div>

      {/* Operational KPI summary cards */}
      <div className="stat-grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
        <div className="stat-card">
          <div className="stat-label">Total Volume</div>
          <div className="stat-value">{summary.total || 0}</div>
          <div className="stat-change">All registered tickets</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Under Review / Pending</div>
          <div className="stat-value warning">{summary.pending || 0}</div>
          <div className="stat-change">Awaiting triage/staff</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">In Progress</div>
          <div className="stat-value accent">{summary.in_progress || 0}</div>
          <div className="stat-change">Active maintenance</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Resolved / Closed</div>
          <div className="stat-value success">{summary.resolved || 0}</div>
          <div className="stat-change">Successfully verified</div>
        </div>
        <div className="stat-card" style={summary.overdue > 0 ? { borderColor: 'var(--danger)', borderWidth: 2 } : {}}>
          <div className="stat-label" style={summary.overdue > 0 ? { color: 'var(--danger)' } : {}}>Overdue SLA</div>
          <div className="stat-value danger">{summary.overdue || 0}</div>
          <div className="stat-change">Breached resolution deadline</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Avg Resolution Time</div>
          <div className="stat-value">{summary.avg_resolution_hours || 0}h</div>
          <div className="stat-change">Mean time to resolve</div>
        </div>
      </div>

      {/* Charts Section */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-5)', marginBottom: 'var(--space-5)' }}>
        {/* Complaints by Category Chart */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Complaints by Category</span>
          </div>
          <div style={{ height: 260 }}>
            {by_category.length === 0 ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>No category data</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={by_category} layout="vertical" margin={{ top: 10, right: 30, left: 40, bottom: 5 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="name" tick={{ fontSize: 11, fill: 'var(--text-secondary)' }} width={110} />
                  <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
                  <Bar dataKey="count" fill="var(--accent)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Complaints by Status Distribution Chart */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Status Breakdown</span>
          </div>
          <div style={{ height: 260 }}>
            {by_status.length === 0 ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>No status data</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={by_status}
                    dataKey="count"
                    nameKey="status"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    innerRadius={45}
                    paddingAngle={3}
                  >
                    {by_status.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={PALETTE[index % PALETTE.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Monthly Trend & Recurring Problems */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 'var(--space-5)' }}>
        {/* Monthly Trend */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Submission Trend (Recent Months)</span>
          </div>
          <div style={{ height: 240 }}>
            {monthly_trend.length === 0 ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>No trend data available</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={monthly_trend} margin={{ top: 10, right: 20, left: -10, bottom: 5 }}>
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
                  <Line type="monotone" dataKey="count" stroke="var(--accent)" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Recurring Problems Analysis */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">Recurring Problems</span>
          </div>
          <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
            High-frequency locations &amp; categories that warrant root cause investigation.
          </p>

          <div>
            <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
              Top Incident Hotspots
            </div>
            {recurring_problems.top_locations?.length > 0 ? (
              recurring_problems.top_locations.map((loc, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--border-mid)', fontSize: 'var(--text-sm)' }}>
                  <span style={{ color: 'var(--text-primary)' }}>{loc.location}</span>
                  <span style={{ fontWeight: 600, color: 'var(--accent)' }}>{loc.count} reports</span>
                </div>
              ))
            ) : (
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>No location patterns found.</div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
