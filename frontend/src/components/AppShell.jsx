import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useState, useEffect, useRef } from 'react';
import { notifications as notifApi } from '../services/api';
import {
  LayoutDashboard, FileText, PlusCircle, AlertTriangle,
  BookOpen, Bell, Settings, LogOut, User, Shield,
  Users, BarChart2, ChevronDown, List
} from 'lucide-react';

function NavItem({ to, icon: Icon, label, badge }) {
  return (
    <NavLink to={to} className={({ isActive }) => `sidebar-nav-item ${isActive ? 'active' : ''}`}>
      <Icon size={16} className="nav-icon" />
      {label}
      {badge > 0 && <span className="nav-badge">{badge > 99 ? '99+' : badge}</span>}
    </NavLink>
  );
}

export default function AppShell({ children, pageTitle = 'ResolveIQ' }) {
  const { user, logout } = useAuth();
  const { success } = useToast();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const menuRef = useRef(null);

  useEffect(() => {
    notifApi.list({ unread: 'true' })
      .then(d => setUnreadCount(d.unread_count || 0))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const handler = (e) => { if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false); };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const handleLogout = async () => {
    await logout();
    success('Logged out successfully.');
    navigate('/login');
  };

  const initials = user
    ? (user.first_name?.[0] || user.username[0]).toUpperCase() + (user.last_name?.[0] || '').toUpperCase()
    : '??';

  const isAdmin = user?.is_admin;

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="sidebar-logo-mark">R</div>
          <span className="sidebar-logo-text">Resolve<span>IQ</span></span>
        </div>

        <nav className="sidebar-section">
          {isAdmin ? (
            <>
              <div className="sidebar-section-label">Admin</div>
              <NavItem to="/admin" icon={BarChart2} label="Dashboard" />
              <NavItem to="/admin/complaints" icon={List} label="All Complaints" />
              <NavItem to="/admin/incidents" icon={AlertTriangle} label="Incidents" />
              <NavItem to="/admin/knowledge" icon={BookOpen} label="Knowledge Base" />
              <NavItem to="/admin/categories" icon={FileText} label="Categories" />
              <NavItem to="/admin/users" icon={Users} label="Users" />
              <div className="sidebar-section-label" style={{ marginTop: 'var(--space-3)' }}>Personal</div>
              <NavItem to="/dashboard" icon={LayoutDashboard} label="My Dashboard" />
              <NavItem to="/submit" icon={PlusCircle} label="Submit Request" />
              <NavItem to="/my-complaints" icon={FileText} label="My Requests" />
            </>
          ) : (
            <>
              <div className="sidebar-section-label">Navigation</div>
              <NavItem to="/dashboard" icon={LayoutDashboard} label="Overview" />
              <NavItem to="/my-complaints" icon={FileText} label="My Requests" />
              <NavItem to="/submit" icon={PlusCircle} label="Submit Request" />
              <NavItem to="/incidents" icon={AlertTriangle} label="Incident Center" />
              <NavItem to="/knowledge" icon={BookOpen} label="Knowledge Base" />
            </>
          )}

          <NavItem to="/notifications" icon={Bell} label="Notifications" badge={unreadCount} />
          <NavItem to="/settings" icon={Settings} label="Settings" />
        </nav>

        {/* Sidebar footer — user info */}
        <div className="sidebar-footer">
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', padding: 'var(--space-2) var(--space-2)' }}>
            <div className="user-avatar" style={{ width: 32, height: 32, fontSize: 'var(--text-xs)' }}>{initials}</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {user?.first_name ? `${user.first_name} ${user.last_name}` : user?.username}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', textTransform: 'capitalize' }}>
                {isAdmin ? 'Administrator' : 'User'}
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main area */}
      <div className="main-area">
        {/* Top header */}
        <header className="top-header">
          <div className="header-breadcrumb">
            <strong>{pageTitle}</strong>
          </div>
          <div className="header-actions">
            <div className="user-menu-wrap" ref={menuRef}>
              <button className="user-menu-btn" onClick={() => setMenuOpen(o => !o)}>
                <div className="user-avatar">{initials}</div>
                <span style={{ fontSize: 'var(--text-sm)' }}>
                  {user?.first_name || user?.username}
                </span>
                <ChevronDown size={14} />
              </button>

              {menuOpen && (
                <div className="user-dropdown">
                  <div className="dropdown-item" style={{ cursor: 'default', flexDirection: 'column', alignItems: 'flex-start', gap: 2, background: 'var(--surface-alt)' }}>
                    <span style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>{user?.full_name || user?.username}</span>
                    <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>{user?.email}</span>
                  </div>
                  <div className="dropdown-divider" />
                  <div className="dropdown-item" onClick={() => { navigate('/settings'); setMenuOpen(false); }}>
                    <User size={14} /> Profile & Settings
                  </div>
                  {isAdmin && (
                    <div className="dropdown-item" onClick={() => { navigate('/admin'); setMenuOpen(false); }}>
                      <Shield size={14} /> Admin Dashboard
                    </div>
                  )}
                  <div className="dropdown-divider" />
                  <div className="dropdown-item danger" onClick={handleLogout}>
                    <LogOut size={14} /> Log Out
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="page-content">
          {children}
        </main>
      </div>
    </div>
  );
}
