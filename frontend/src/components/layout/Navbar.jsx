import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  Menu,
  X,
  LayoutDashboard,
  BarChart3,
  History,
  LogOut,
  LogIn,
  UserPlus,
  User,
} from 'lucide-react';
import { useAuth } from '../../context/useAuth';

const navLinks = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/results', label: 'Analysis Results', icon: BarChart3 },
  { to: '/history', label: 'History', icon: History },
];

/**
 * Top navigation bar with CareerMatch AI branding, auth status, and mobile menu.
 */
export default function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const { user, isAuthenticated, loading, signOut } = useAuth();
  const navigate = useNavigate();

  const linkClass = ({ isActive }) =>
    `inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
      isActive
        ? 'bg-slate-800/90 text-white border border-slate-700/80'
        : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50'
    }`;

  const handleLogout = async () => {
    if (signingOut) return;
    setSigningOut(true);
    try {
      await signOut();
      setMobileOpen(false);
      navigate('/', { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#070b14]/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        {/* Brand Logo */}
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-blue-600/20 transition-transform duration-200 group-hover:scale-105">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          <div className="flex flex-col">
            <span className="text-base font-bold tracking-tight text-white">
              CareerMatch <span className="text-blue-400">AI</span>
            </span>
          </div>
        </Link>

        {/* Desktop Links */}
        <nav className="hidden items-center gap-1.5 md:flex" aria-label="Main navigation">
          {navLinks.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={linkClass}>
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Right Auth & Action Controls */}
        <div className="hidden items-center gap-2.5 md:flex">
          {loading ? null : isAuthenticated ? (
            <>
              <span
                title={user?.email || ''}
                className="inline-flex max-w-[190px] items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-1.5 text-xs text-slate-300"
              >
                <User className="h-3.5 w-3.5 shrink-0 text-blue-400" />
                <span className="truncate">{user?.email || 'Signed in'}</span>
              </span>
              <Link
                to="/dashboard"
                className="rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-3.5 py-2 text-xs font-medium text-white shadow-md shadow-blue-600/20 transition-all hover:from-blue-500 hover:to-violet-500"
              >
                New Analysis
              </Link>
              <button
                type="button"
                disabled={signingOut}
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-800/70 px-3 py-2 text-xs font-medium text-slate-200 transition-colors hover:bg-slate-800 hover:text-white disabled:opacity-50 cursor-pointer"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-slate-800/60 hover:text-white"
              >
                <LogIn className="h-4 w-4" />
                Login
              </Link>
              <Link
                to="/signup"
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-sm font-medium text-white shadow-md shadow-blue-600/20 transition-all hover:from-blue-500 hover:to-violet-500"
              >
                <UserPlus className="h-4 w-4" />
                Signup
              </Link>
            </>
          )}
        </div>

        {/* Mobile Toggle */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80 p-2 text-slate-300 hover:text-white md:hidden"
          aria-label="Toggle navigation menu"
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="border-t border-slate-800/80 bg-[#0a0f1d] px-4 py-3 md:hidden">
          <nav className="flex flex-col gap-1.5" aria-label="Mobile navigation">
            {navLinks.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={linkClass}
                onClick={() => setMobileOpen(false)}
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}

            <div className="mt-2 border-t border-slate-800/80 pt-3 flex flex-col gap-2">
              {loading ? null : isAuthenticated ? (
                <>
                  <div className="flex items-center gap-2 px-3 py-1.5 text-xs text-slate-400">
                    <User className="h-3.5 w-3.5 text-blue-400" />
                    <span className="truncate">{user?.email || 'Signed in'}</span>
                  </div>
                  <button
                    type="button"
                    disabled={signingOut}
                    onClick={handleLogout}
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-700/80 bg-slate-800/70 px-3.5 py-2 text-sm font-medium text-slate-200 hover:text-white cursor-pointer"
                  >
                    <LogOut className="h-4 w-4" />
                    Logout
                  </button>
                </>
              ) : (
                <div className="flex items-center gap-2">
                  <Link
                    to="/login"
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 rounded-xl border border-slate-700/80 bg-slate-800/70 px-3.5 py-2 text-center text-sm font-medium text-slate-200"
                  >
                    Login
                  </Link>
                  <Link
                    to="/signup"
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-3.5 py-2 text-center text-sm font-medium text-white"
                  >
                    Signup
                  </Link>
                </div>
              )}
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
