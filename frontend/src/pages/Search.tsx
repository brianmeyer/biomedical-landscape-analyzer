/**
 * Literature Search Page
 *
 * Configure and execute PubMed searches with glassmorphic UI.
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FiSearch, FiPlus, FiX } from 'react-icons/fi';
import { useAppStore } from '@/store';
import { api } from '@/services/api';
import type { SearchCriteria } from '@/types';

export default function Search() {
  const navigate = useNavigate();
  const { currentSession, setLoading } = useAppStore();
  const [keywords, setKeywords] = useState<string[]>([]);
  const [keywordInput, setKeywordInput] = useState('');
  const [meshTerms, setMeshTerms] = useState<string[]>([]);
  const [meshInput, setMeshInput] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [maxResults, setMaxResults] = useState(500);

  const handleAddKeyword = () => {
    if (keywordInput.trim() && !keywords.includes(keywordInput.trim())) {
      setKeywords([...keywords, keywordInput.trim()]);
      setKeywordInput('');
    }
  };

  const handleRemoveKeyword = (keyword: string) => {
    setKeywords(keywords.filter((k) => k !== keyword));
  };

  const handleAddMesh = () => {
    if (meshInput.trim() && !meshTerms.includes(meshInput.trim())) {
      setMeshTerms([...meshTerms, meshInput.trim()]);
      setMeshInput('');
    }
  };

  const handleRemoveMesh = (term: string) => {
    setMeshTerms(meshTerms.filter((t) => t !== term));
  };

  const handleSearch = async () => {
    if (!currentSession || keywords.length === 0) return;

    const criteria: SearchCriteria = {
      keywords,
      mesh_terms: meshTerms,
      date_range: dateFrom || dateTo ? { from: dateFrom, to: dateTo } : undefined,
      max_results: maxResults,
    };

    setLoading(true, 'Searching PubMed...');

    try {
      await api.searchPubMed(currentSession.session_id, criteria);
      navigate('/results');
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setLoading(false);
    }
  };

  // Auto-populate from research requirements
  const requirements = currentSession?.research_requirements;

  return (
    <div className="page-container">
      <div className="space-y-6">
        {/* Header */}
        <div className="glass-card p-6">
          <h1 className="text-3xl font-bold text-dark-text mb-2">Literature Search</h1>
          <p className="text-dark-muted">
            Configure your PubMed search using keywords, MeSH terms, and filters
          </p>
        </div>

        {/* Auto-populate suggestion */}
        {requirements && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card p-6 bg-primary-500/5 border-primary-500/30"
          >
            <h3 className="font-semibold text-primary-400 mb-3">💡 Suggested Search Terms</h3>
            <p className="text-sm text-dark-text mb-3">
              Based on your research question, we recommend these search terms:
            </p>
            <div className="flex flex-wrap gap-2">
              {[
                requirements.population,
                requirements.intervention,
                requirements.outcome,
              ]
                .filter(Boolean)
                .map((term, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      if (term && !keywords.includes(term)) {
                        setKeywords([...keywords, term]);
                      }
                    }}
                    className="badge-primary hover:bg-primary-500/20 transition-colors cursor-pointer"
                  >
                    + {term}
                  </button>
                ))}
            </div>
          </motion.div>
        )}

        {/* Search Configuration */}
        <div className="glass-card p-6 space-y-6">
          {/* Keywords */}
          <div>
            <label className="block text-sm font-medium text-dark-text mb-3">
              Keywords *
            </label>
            <div className="flex space-x-2 mb-3">
              <input
                type="text"
                value={keywordInput}
                onChange={(e) => setKeywordInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleAddKeyword()}
                placeholder="Enter keyword and press Enter"
                className="glass-input flex-1"
              />
              <button onClick={handleAddKeyword} className="glass-button">
                <FiPlus />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {keywords.map((keyword) => (
                <span key={keyword} className="badge badge-primary flex items-center space-x-2">
                  <span>{keyword}</span>
                  <button
                    onClick={() => handleRemoveKeyword(keyword)}
                    className="hover:text-red-400 transition-colors"
                  >
                    <FiX className="w-4 h-4" />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div className="divider" />

          {/* MeSH Terms */}
          <div>
            <label className="block text-sm font-medium text-dark-text mb-3">
              MeSH Terms (Optional)
            </label>
            <div className="flex space-x-2 mb-3">
              <input
                type="text"
                value={meshInput}
                onChange={(e) => setMeshInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleAddMesh()}
                placeholder="Enter MeSH term and press Enter"
                className="glass-input flex-1"
              />
              <button onClick={handleAddMesh} className="glass-button">
                <FiPlus />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {meshTerms.map((term) => (
                <span key={term} className="badge badge-success flex items-center space-x-2">
                  <span>{term}</span>
                  <button
                    onClick={() => handleRemoveMesh(term)}
                    className="hover:text-red-400 transition-colors"
                  >
                    <FiX className="w-4 h-4" />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div className="divider" />

          {/* Filters */}
          <div className="grid md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-dark-text mb-2">
                Date From
              </label>
              <input
                type="text"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                placeholder="YYYY"
                className="glass-input"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-dark-text mb-2">
                Date To
              </label>
              <input
                type="text"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                placeholder="YYYY"
                className="glass-input"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-dark-text mb-2">
                Max Results
              </label>
              <input
                type="number"
                value={maxResults}
                onChange={(e) => setMaxResults(parseInt(e.target.value))}
                min={1}
                max={10000}
                className="glass-input"
              />
            </div>
          </div>
        </div>

        {/* Search Button */}
        <button
          onClick={handleSearch}
          disabled={keywords.length === 0}
          className="w-full glass-button-primary text-lg py-4 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
        >
          <FiSearch className="w-5 h-5" />
          <span>Search PubMed</span>
        </button>
      </div>
    </div>
  );
}
