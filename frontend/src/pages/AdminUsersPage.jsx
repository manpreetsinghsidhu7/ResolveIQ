import { useState, useEffect } from 'react';
import AppShell from '../components/AppShell';
import { auth as authApi } from '../services/api';
import { useToast } from '../context/ToastContext';
import { Users, Shield, User } from 'lucide-react';

export default function AdminUsersPage() {
  const { success, error: showError } = useToast();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchUsers = () => {
    setLoading(true);
    authApi.listUsers()
      .then(d => setUsers(d.users || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleRoleChange = async (userId, newRole) => {
    try {
      await authApi.updateUser(userId, { role: newRole });
      success('User role updated.');
      fetchUsers();
    } catch (err) {
      showError(err.message || 'Failed to update role.');
    }
  };

  return (
    <AppShell pageTitle="User Management">
      <div className="page-header">
        <div>
          <h1 className="page-title">User &amp; Staff Access</h1>
          <p className="page-subtitle">Manage system users, designate responsible maintenance staff, and assign administrator privileges.</p>
        </div>
      </div>

      <div className="card" style={{ padding: 0, maxWidth: 960 }}>
        {loading ? (
          <div style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}>Loading users…</div>
        ) : (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Email</th>
                  <th>Department</th>
                  <th>System Role</th>
                  <th>Change Role</th>
                </tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                        <div className="user-avatar" style={{ width: 28, height: 28, fontSize: '11px' }}>
                          {(u.first_name?.[0] || u.username[0]).toUpperCase()}
                        </div>
                        <div>
                          <div style={{ fontWeight: 600 }}>{u.full_name}</div>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>@{u.username}</div>
                        </div>
                      </div>
                    </td>
                    <td style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{u.email || '—'}</td>
                    <td style={{ fontSize: 'var(--text-xs)' }}>{u.department || '—'}</td>
                    <td>
                      <span className={`badge ${u.role === 'admin' ? 'badge-in_progress' : u.role === 'staff' ? 'badge-assigned' : 'badge-closed'}`}>
                        {u.role.toUpperCase()}
                      </span>
                    </td>
                    <td>
                      <select
                        className="filter-select"
                        style={{ height: 30, fontSize: '12px' }}
                        value={u.role}
                        onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      >
                        <option value="user">Regular User</option>
                        <option value="staff">Responsible Staff</option>
                        <option value="admin">Administrator</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
