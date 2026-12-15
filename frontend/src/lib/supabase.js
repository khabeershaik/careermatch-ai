import { createClient } from '@supabase/supabase-js';

const PLACEHOLDER_VALUES = new Set([
  '',
  'https://your-project-ref.supabase.co',
  'your_supabase_anon_key_here',
]);

const env = import.meta.env || {};
const supabaseUrl = (env.VITE_SUPABASE_URL || '').trim();
const supabaseAnonKey = (env.VITE_SUPABASE_ANON_KEY || '').trim();

export const isSupabaseConfigured =
  !PLACEHOLDER_VALUES.has(supabaseUrl) &&
  !PLACEHOLDER_VALUES.has(supabaseAnonKey) &&
  supabaseUrl.startsWith('http');

/**
 * Browser-safe Supabase client initialized using only the public anon key.
 * Returns null if environment variables have not been configured yet.
 */
export const supabase = isSupabaseConfigured
  ? createClient(supabaseUrl, supabaseAnonKey)
  : null;
