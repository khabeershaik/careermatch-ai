import React from 'react';
import Navbar from './Navbar';
import Footer from './Footer';

/**
 * Shared layout shell wrapping every page with subtle ambient gradients,
 * sticky navbar, and footer.
 */
export default function AppLayout({ children }) {
  return (
    <div className="relative flex min-h-screen flex-col bg-[#070b14] text-slate-100 overflow-x-hidden">
      {/* Subtle ambient background glows */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-x-0 top-0 -z-10 h-[500px] bg-[radial-gradient(ellipse_75%_50%_at_50%_-10%,rgba(59,130,246,0.16),transparent)]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed right-0 top-1/3 -z-10 h-96 w-96 rounded-full bg-violet-600/10 blur-[120px]"
      />

      <Navbar />
      <main className="flex-1">{children}</main>
      <Footer />
    </div>
  );
}
