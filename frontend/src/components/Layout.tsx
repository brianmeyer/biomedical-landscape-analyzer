/**
 * App Layout Component
 *
 * Provides glassmorphic navigation and container for app pages.
 */

import { Outlet, NavLink, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { FiHome, FiSearch, FiBarChart2, FiMenu, FiX } from 'react-icons/fi';
import { HiOutlineBeaker } from 'react-icons/hi';
import { useAppStore } from '@/store';
import SessionIndicator from './SessionIndicator';
import ChatPanel from './ChatPanel';

const navItems = [
  { path: '/research', label: 'Research', icon: HiOutlineBeaker },
  { path: '/search', label: 'Search', icon: FiSearch },
  { path: '/results', label: 'Results', icon: FiBarChart2 },
];

export default function Layout() {
  const location = useLocation();
  const { sidebarOpen, toggleSidebar } = useAppStore();

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navigation Bar */}
      <nav className="fixed top-0 left-0 right-0 z-50 glass-card border-b border-glass-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <NavLink to="/" className="flex items-center space-x-3 group">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center shadow-glow">
                <HiOutlineBeaker className="w-6 h-6 text-white" />
              </div>
              <div className="hidden md:block">
                <h1 className="text-xl font-bold text-gradient">
                  Biomedical Analyzer
                </h1>
                <p className="text-xs text-dark-muted">Research Platform</p>
              </div>
            </NavLink>

            {/* Navigation Links */}
            <div className="hidden md:flex items-center space-x-2">
              {navItems.map((item) => {
                const Icon = item.icon;
                const isActive = location.pathname === item.path;

                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    className={`relative px-4 py-2 rounded-lg flex items-center space-x-2 transition-all duration-300 ${
                      isActive
                        ? 'text-primary-400'
                        : 'text-dark-muted hover:text-dark-text'
                    }`}
                  >
                    {isActive && (
                      <motion.div
                        layoutId="activeNav"
                        className="absolute inset-0 bg-primary-500/10 border border-primary-500/30 rounded-lg"
                        transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                      />
                    )}
                    <Icon className="w-5 h-5 relative z-10" />
                    <span className="font-medium relative z-10">{item.label}</span>
                  </NavLink>
                );
              })}
            </div>

            {/* Session Indicator & Mobile Menu */}
            <div className="flex items-center space-x-4">
              <SessionIndicator />

              {/* Mobile Menu Button */}
              <button
                onClick={toggleSidebar}
                className="md:hidden glass-button p-2"
                aria-label="Toggle menu"
              >
                {sidebarOpen ? <FiX className="w-5 h-5" /> : <FiMenu className="w-5 h-5" />}
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Mobile Navigation Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ x: '100%' }}
            animate={{ x: 0 }}
            exit={{ x: '100%' }}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            className="fixed top-16 right-0 bottom-0 w-64 glass-card border-l border-glass-border z-40 md:hidden"
          >
            <div className="p-4 space-y-2">
              {navItems.map((item) => {
                const Icon = item.icon;
                const isActive = location.pathname === item.path;

                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    onClick={toggleSidebar}
                    className={`flex items-center space-x-3 px-4 py-3 rounded-lg transition-all duration-300 ${
                      isActive
                        ? 'bg-primary-500/10 border border-primary-500/30 text-primary-400'
                        : 'hover:bg-glass-hover text-dark-muted'
                    }`}
                  >
                    <Icon className="w-5 h-5" />
                    <span className="font-medium">{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <main className="flex-1 pt-16">
        <AnimatePresence mode="wait">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3 }}
            className="h-full"
          >
            <Outlet />
          </motion.div>
        </AnimatePresence>
      </main>

      {/* Chat Panel */}
      <ChatPanel />
    </div>
  );
}
