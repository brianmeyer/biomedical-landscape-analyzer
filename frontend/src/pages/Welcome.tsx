/**
 * Welcome / Landing Page
 *
 * Minimal Apple-inspired landing page with glassmorphic design.
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FiArrowRight, FiZap, FiTrendingUp, FiCpu } from 'react-icons/fi';
import { HiOutlineBeaker } from 'react-icons/hi';
import { useAppStore } from '@/store';
import { api } from '@/services/api';

export default function Welcome() {
  const navigate = useNavigate();
  const { setCurrentSession, setLoading } = useAppStore();
  const [sessionTitle, setSessionTitle] = useState('');
  const [showForm, setShowForm] = useState(false);

  const handleQuickStart = async () => {
    setLoading(true, 'Creating session...');

    try {
      const session = await api.createSession(
        sessionTitle || 'New Research Session',
        'Quick start research session'
      );
      setCurrentSession(session);
      navigate('/research');
    } catch (error) {
      console.error('Failed to create session:', error);
    } finally {
      setLoading(false);
    }
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.2,
      },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { type: 'spring', damping: 20, stiffness: 100 },
    },
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 overflow-hidden relative">
      {/* Animated background gradients */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <motion.div
          animate={{
            scale: [1, 1.2, 1],
            rotate: [0, 90, 0],
          }}
          transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
          className="absolute -top-1/2 -left-1/2 w-full h-full bg-gradient-radial from-primary-500/20 to-transparent blur-3xl"
        />
        <motion.div
          animate={{
            scale: [1.2, 1, 1.2],
            rotate: [90, 0, 90],
          }}
          transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
          className="absolute -bottom-1/2 -right-1/2 w-full h-full bg-gradient-radial from-purple-500/20 to-transparent blur-3xl"
        />
      </div>

      {/* Content */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="relative z-10 max-w-4xl w-full space-y-12"
      >
        {/* Logo & Title */}
        <motion.div variants={itemVariants} className="text-center space-y-6">
          <div className="flex justify-center">
            <motion.div
              whileHover={{ scale: 1.05, rotate: 5 }}
              className="w-20 h-20 rounded-2xl bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center shadow-glow"
            >
              <HiOutlineBeaker className="w-12 h-12 text-white" />
            </motion.div>
          </div>

          <div>
            <h1 className="text-6xl md:text-7xl font-bold mb-4">
              <span className="text-gradient">Biomedical</span>
              <br />
              <span className="text-dark-text">Landscape Analyzer</span>
            </h1>
            <p className="text-xl text-dark-muted max-w-2xl mx-auto">
              AI-powered systematic review platform for biomedical research
            </p>
          </div>
        </motion.div>

        {/* Features */}
        <motion.div variants={itemVariants} className="grid md:grid-cols-3 gap-4">
          {[
            {
              icon: FiZap,
              title: 'Lightning Fast',
              description: 'Automated literature analysis with AI',
            },
            {
              icon: FiTrendingUp,
              title: 'Smart Insights',
              description: 'Discover trends and research gaps',
            },
            {
              icon: FiCpu,
              title: 'Multi-Agent',
              description: 'Specialized AI agents for each task',
            },
          ].map((feature, idx) => (
            <motion.div
              key={idx}
              whileHover={{ scale: 1.05, y: -5 }}
              className="glass-card p-6 text-center space-y-3"
            >
              <div className="w-12 h-12 rounded-xl bg-primary-500/10 mx-auto flex items-center justify-center">
                <feature.icon className="w-6 h-6 text-primary-400" />
              </div>
              <h3 className="font-semibold text-dark-text">{feature.title}</h3>
              <p className="text-sm text-dark-muted">{feature.description}</p>
            </motion.div>
          ))}
        </motion.div>

        {/* CTA Section */}
        <motion.div variants={itemVariants} className="text-center space-y-6">
          {!showForm ? (
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setShowForm(true)}
              className="glass-button-primary text-lg px-8 py-4 inline-flex items-center space-x-2"
            >
              <span>Start New Research</span>
              <FiArrowRight className="w-5 h-5" />
            </motion.button>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-8 max-w-md mx-auto space-y-4"
            >
              <h3 className="text-2xl font-semibold text-dark-text">Create Session</h3>
              <input
                type="text"
                placeholder="Research Title (optional)"
                value={sessionTitle}
                onChange={(e) => setSessionTitle(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleQuickStart()}
                className="glass-input"
                autoFocus
              />
              <div className="flex space-x-3">
                <button
                  onClick={handleQuickStart}
                  className="flex-1 glass-button-primary"
                >
                  Continue
                </button>
                <button
                  onClick={() => setShowForm(false)}
                  className="px-6 glass-button"
                >
                  Cancel
                </button>
              </div>
            </motion.div>
          )}

          <p className="text-sm text-dark-muted">
            Powered by AI • PubMed Integration • Export to Multiple Formats
          </p>
        </motion.div>

        {/* Stats */}
        <motion.div
          variants={itemVariants}
          className="glass-card p-6 grid grid-cols-3 gap-6 text-center"
        >
          {[
            { label: 'Papers Analyzed', value: '10M+' },
            { label: 'Research Sessions', value: '50K+' },
            { label: 'Time Saved', value: '90%' },
          ].map((stat, idx) => (
            <div key={idx}>
              <p className="text-3xl font-bold text-gradient">{stat.value}</p>
              <p className="text-sm text-dark-muted mt-1">{stat.label}</p>
            </div>
          ))}
        </motion.div>
      </motion.div>

      {/* Footer */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1 }}
        className="absolute bottom-6 text-center text-sm text-dark-muted"
      >
        Built for researchers, by researchers 🧬
      </motion.div>
    </div>
  );
}
