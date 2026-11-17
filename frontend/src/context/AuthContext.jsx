import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { auth } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchMe = useCallback(async () => {
    try {
      // Ensure CSRF cookie is set first
      await auth.csrf();
      const data = await auth.me();
      setUser(data.authenticated ? data.user : null);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchMe(); }, [fetchMe]);

  const login = useCallback(async (credentials) => {
    const data = await auth.login(credentials);
    setUser(data.user);
    return data;
  }, []);

  const logout = useCallback(async () => {
    await auth.logout();
    setUser(null);
  }, []);

  const register = useCallback(async (formData) => {
    const data = await auth.register(formData);
    setUser(data.user);
    return data;
  }, []);

  const refreshUser = useCallback(async () => {
    const data = await auth.me();
    if (data.authenticated) setUser(data.user);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, register, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
};
