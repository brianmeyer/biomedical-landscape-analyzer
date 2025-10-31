/**
 * Results Page
 *
 * View and manage search results with glassmorphic cards.
 */

import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { FiCheck, FiX, FiClock, FiExternalLink } from 'react-icons/fi';
import { useAppStore } from '@/store';
import { api } from '@/services/api';
import type { Paper, InclusionDecision } from '@/types';

export default function Results() {
  const { currentSession, papers, setPapers, updatePaper } = useAppStore();
  const [filter, setFilter] = useState<InclusionDecision | 'all'>('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPapers();
  }, [currentSession]);

  const loadPapers = async () => {
    if (!currentSession) return;

    setLoading(true);
    try {
      const fetchedPapers = await api.getPapers(currentSession.session_id);
      setPapers(fetchedPapers);
    } catch (error) {
      console.error('Failed to load papers:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (pmid: string, decision: InclusionDecision) => {
    if (!currentSession) return;

    try {
      await api.updatePaper(currentSession.session_id, pmid, {
        inclusion_decision: decision,
      });
      updatePaper(pmid, { inclusion_decision: decision });
    } catch (error) {
      console.error('Failed to update paper:', error);
    }
  };

  const filteredPapers = papers.filter((paper) => {
    if (filter === 'all') return true;
    return paper.inclusion_decision === filter;
  });

  const stats = {
    total: papers.length,
    included: papers.filter((p) => p.inclusion_decision === 'included').length,
    excluded: papers.filter((p) => p.inclusion_decision === 'excluded').length,
    pending: papers.filter((p) => !p.inclusion_decision || p.inclusion_decision === 'pending')
      .length,
  };

  const getDecisionColor = (decision?: InclusionDecision) => {
    switch (decision) {
      case 'included':
        return 'border-green-500/30 bg-green-500/5';
      case 'excluded':
        return 'border-red-500/30 bg-red-500/5';
      case 'maybe':
        return 'border-yellow-500/30 bg-yellow-500/5';
      default:
        return 'border-glass-border bg-glass-bg';
    }
  };

  if (loading) {
    return (
      <div className="page-container flex items-center justify-center min-h-[50vh]">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-dark-muted">Loading papers...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="space-y-6">
        {/* Header & Stats */}
        <div className="glass-card p-6">
          <h1 className="text-3xl font-bold text-dark-text mb-4">Search Results</h1>

          <div className="grid grid-cols-4 gap-4">
            <div className="text-center">
              <p className="text-3xl font-bold text-dark-text">{stats.total}</p>
              <p className="text-sm text-dark-muted mt-1">Total Papers</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-green-400">{stats.included}</p>
              <p className="text-sm text-dark-muted mt-1">Included</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-red-400">{stats.excluded}</p>
              <p className="text-sm text-dark-muted mt-1">Excluded</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-yellow-400">{stats.pending}</p>
              <p className="text-sm text-dark-muted mt-1">Pending</p>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="glass-card p-4">
          <div className="flex space-x-2">
            {(['all', 'pending', 'included', 'excluded'] as const).map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-4 py-2 rounded-lg font-medium transition-all ${
                  filter === f
                    ? 'bg-primary-500 text-white'
                    : 'text-dark-muted hover:bg-glass-hover'
                }`}
              >
                {f.charAt(0).toUpperCase() + f.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {/* Papers List */}
        {filteredPapers.length === 0 ? (
          <div className="glass-card p-12 text-center">
            <p className="text-dark-muted">No papers found. Try adjusting your filters.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredPapers.map((paper, idx) => (
              <motion.div
                key={paper.pmid}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
                className={`glass-card p-6 ${getDecisionColor(paper.inclusion_decision)} border transition-all hover:shadow-glass-lg`}
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold text-dark-text mb-2">
                      {paper.title}
                    </h3>

                    <div className="flex flex-wrap items-center gap-3 text-sm text-dark-muted mb-3">
                      <span>{paper.journal}</span>
                      <span>•</span>
                      <span>{new Date(paper.publication_date).getFullYear()}</span>
                      <span>•</span>
                      <span>{paper.authors.slice(0, 3).join(', ')}</span>
                      {paper.authors.length > 3 && <span>et al.</span>}
                    </div>

                    <p className="text-sm text-dark-muted line-clamp-3 mb-4">
                      {paper.abstract}
                    </p>

                    <div className="flex items-center space-x-2">
                      <a
                        href={`https://pubmed.ncbi.nlm.nih.gov/${paper.pmid}/`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-primary-400 hover:text-primary-300 text-sm flex items-center space-x-1"
                      >
                        <span>View on PubMed</span>
                        <FiExternalLink className="w-4 h-4" />
                      </a>
                    </div>
                  </div>

                  {/* Decision Buttons */}
                  <div className="flex flex-col space-y-2">
                    <button
                      onClick={() => handleDecision(paper.pmid, 'included')}
                      className={`p-2 rounded-lg transition-all ${
                        paper.inclusion_decision === 'included'
                          ? 'bg-green-500 text-white'
                          : 'glass-button hover:bg-green-500/10'
                      }`}
                      title="Include"
                    >
                      <FiCheck className="w-5 h-5" />
                    </button>
                    <button
                      onClick={() => handleDecision(paper.pmid, 'maybe')}
                      className={`p-2 rounded-lg transition-all ${
                        paper.inclusion_decision === 'maybe'
                          ? 'bg-yellow-500 text-white'
                          : 'glass-button hover:bg-yellow-500/10'
                      }`}
                      title="Maybe"
                    >
                      <FiClock className="w-5 h-5" />
                    </button>
                    <button
                      onClick={() => handleDecision(paper.pmid, 'excluded')}
                      className={`p-2 rounded-lg transition-all ${
                        paper.inclusion_decision === 'excluded'
                          ? 'bg-red-500 text-white'
                          : 'glass-button hover:bg-red-500/10'
                      }`}
                      title="Exclude"
                    >
                      <FiX className="w-5 h-5" />
                    </button>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
