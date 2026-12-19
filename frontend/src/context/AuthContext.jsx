import React, { useEffect, useState } from 'react';
import { isSupabaseConfigured, supabase } from '../lib/supabase';
import { AuthContext } from './useAuth';

function formatAuthError(authError) {
  const rawMessage = authError?.message || 'Authentication failed. Please try again.';
  if (
    authError?.status === 429 ||
    /rate limit|too many requests|after \d+ seconds/i.test(rawMessage)
  ) {
    return 'Too many signup or auth email attempts (Supabase rate limit reached). Please wait a few minutes, or log in with an existing account.';
  }
  return rawMessage;
}

/**
 * Provides Supabase session, user, loading, error, and auth actions
 * (signUp, signIn, signOut) to the React component tree.
 */
export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(Boolean(isSupabaseConfigured));
  const [error, setError] = useState('');

  useEffect(() => {
    if (!supabase) return undefined;

    let isMounted = true;

    supabase.auth
      .getSession()
      .then(({ data, error: sessionError }) => {
        if (!isMounted) return;
        if (sessionError) {
          setError(sessionError.message);
        } else {
          setSession(data?.session ?? null);
        }
        setLoading(false);
      })
      .catch((err) => {
        if (!isMounted) return;
        setError(err instanceof Error ? err.message : 'Unable to load session.');
        setLoading(false);
      });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      if (!isMounted) return;
      setSession(nextSession ?? null);
      setLoading(false);
    });

    return () => {
      isMounted = false;
      subscription.unsubscribe();
    };
  }, []);

  const signUp = async ({ email, password }) => {
    if (!supabase) {
      const msg =
        'Supabase authentication is not configured. Please set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in frontend/.env.';
      setError(msg);
      throw new Error(msg);
    }

    setError('');
    const { data, error: signUpError } = await supabase.auth.signUp({
      email: email.trim(),
      password,
    });

    if (signUpError) {
      const friendlyMessage = formatAuthError(signUpError);
      setError(friendlyMessage);
      throw new Error(friendlyMessage);
    }

    return data;
  };

  const signIn = async ({ email, password }) => {
    if (!supabase) {
      const msg =
        'Supabase authentication is not configured. Please set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in frontend/.env.';
      setError(msg);
      throw new Error(msg);
    }

    setError('');
    const { data, error: signInError } = await supabase.auth.signInWithPassword({
      email: email.trim(),
      password,
    });

    if (signInError) {
      const friendlyMessage = formatAuthError(signInError);
      setError(friendlyMessage);
      throw new Error(friendlyMessage);
    }

    return data;
  };

  const signOut = async () => {
    if (!supabase) return;
    setError('');
    const { error: signOutError } = await supabase.auth.signOut();
    if (signOutError) {
      setError(signOutError.message);
      throw new Error(signOutError.message);
    }
    setSession(null);
  };

  const value = {
    session,
    user: session?.user ?? null,
    isAuthenticated: Boolean(session?.user),
    isConfigured: isSupabaseConfigured,
    loading,
    error,
    clearError: () => setError(''),
    signUp,
    signIn,
    signOut,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
