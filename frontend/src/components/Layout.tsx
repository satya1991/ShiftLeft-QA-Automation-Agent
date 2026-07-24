import { Link, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "../context/AuthContext";
import ObservabilityDrawer from "./ObservabilityDrawer";

export default function Layout({ children }: { children: ReactNode }) {
  const location = useLocation();
  const { user, logout } = useAuth();

  return (
    <div className="min-h-dvh flex flex-col bg-gray-50">
      <header className="bg-white border-b border-gray-200 shadow-sm sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-3 sm:px-6 h-14 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2 min-w-0">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-blue-600 to-cyan-400 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 12l2 2 4-4" />
                <circle cx="12" cy="12" r="10" />
              </svg>
            </div>
            <span className="text-base font-bold text-gray-900 truncate">
              ShiftLeft QA
            </span>
          </Link>

          <div className="flex items-center gap-3 sm:gap-5 shrink-0">
            <nav className="flex items-center gap-4 text-sm font-medium">
              <Link
                to="/"
                className={`${
                  location.pathname === "/"
                    ? "text-blue-600"
                    : "text-gray-500 hover:text-gray-900"
                } transition-colors`}
              >
                Dashboard
              </Link>
              <ObservabilityDrawer />
            </nav>

            {user && (
              <div className="flex items-center gap-2 sm:gap-3 border-l border-gray-200 pl-3 sm:pl-5">
                <div className="w-7 h-7 rounded-full bg-blue-100 flex items-center justify-center text-xs font-bold text-blue-700">
                  {user.username.charAt(0).toUpperCase()}
                </div>
                <div className="hidden md:block max-w-[9rem]">
                  <p className="text-sm font-medium text-gray-900 leading-tight truncate">{user.username}</p>
                  <p className="text-xs text-gray-400 truncate">{user.role}</p>
                </div>
                <button
                  onClick={logout}
                  className="text-xs text-gray-400 hover:text-red-500 transition-colors"
                >
                  Sign out
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 w-full">
        <div className="max-w-6xl mx-auto w-full min-w-0 px-3 sm:px-6 py-4 sm:py-6 pb-16 box-border">
          {children}
        </div>
      </main>

      <footer className="bg-white border-t border-gray-200 py-2.5 text-center text-xs text-gray-400 mt-auto">
        ShiftLeft QA Platform &mdash; Contract-Driven AI Testing
      </footer>
    </div>
  );
}
