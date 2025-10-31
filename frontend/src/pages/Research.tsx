/**
 * Research Setup Page
 *
 * Step-by-step wizard for defining research questions using PICO framework.
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { FiArrowRight, FiArrowLeft, FiCheck } from 'react-icons/fi';
import { useAppStore } from '@/store';
import { api } from '@/services/api';
import type { RefinementRequest } from '@/types';

const steps = [
  { id: 'question', title: 'Research Question', description: 'What do you want to study?' },
  { id: 'pico', title: 'PICO Elements', description: 'Define your study parameters' },
  { id: 'criteria', title: 'Criteria', description: 'Inclusion & exclusion rules' },
];

export default function Research() {
  const navigate = useNavigate();
  const { currentSession, setCurrentSession, setLoading } = useAppStore();
  const [currentStep, setCurrentStep] = useState(0);
  const [useExpert, setUseExpert] = useState(false);
  const [expertResponse, setExpertResponse] = useState('');
  const [formData, setFormData] = useState<RefinementRequest>({
    research_question: '',
    population: '',
    intervention: '',
    comparison: '',
    outcome: '',
    additional_context: '',
  });

  const handleNext = () => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1);
    } else {
      handleFinalize();
    }
  };

  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1);
    }
  };

  const handleExpertAdvisory = async () => {
    if (!currentSession) return;

    setLoading(true, 'Consulting expert advisor...');

    try {
      const response = await api.startRefinement(currentSession.session_id, formData);
      setExpertResponse(response.expert_analysis);
      setUseExpert(true);

      if (response.refined_requirements) {
        // Auto-fill form with expert suggestions
        setFormData((prev) => ({
          ...prev,
          ...response.refined_requirements,
        }));
      }
    } catch (error) {
      console.error('Expert advisory failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFinalize = async () => {
    if (!currentSession) return;

    setLoading(true, 'Saving requirements...');

    try {
      await api.updateSession(currentSession.session_id, {
        ...currentSession,
        research_requirements: {
          ...formData,
          keywords: [],
          mesh_terms: [],
        },
      });

      const updatedSession = await api.getSession(currentSession.session_id);
      setCurrentSession(updatedSession);
      navigate('/search');
    } catch (error) {
      console.error('Failed to save requirements:', error);
    } finally {
      setLoading(false);
    }
  };

  const canProceed = () => {
    switch (currentStep) {
      case 0:
        return formData.research_question?.trim().length > 0;
      case 1:
        return (
          formData.population?.trim().length > 0 &&
          formData.intervention?.trim().length > 0 &&
          formData.outcome?.trim().length > 0
        );
      case 2:
        return true; // Criteria is optional
      default:
        return false;
    }
  };

  return (
    <div className="page-container min-h-[calc(100vh-4rem)] flex flex-col">
      {/* Progress Bar */}
      <div className="glass-card p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          {steps.map((step, idx) => (
            <div key={step.id} className="flex items-center flex-1">
              <div
                className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold transition-all duration-300 ${
                  idx < currentStep
                    ? 'bg-primary-500 text-white'
                    : idx === currentStep
                    ? 'bg-primary-500/20 border-2 border-primary-500 text-primary-400'
                    : 'bg-glass-bg border border-glass-border text-dark-muted'
                }`}
              >
                {idx < currentStep ? <FiCheck /> : idx + 1}
              </div>

              {idx < steps.length - 1 && (
                <div className="flex-1 h-1 mx-4 rounded-full bg-glass-bg overflow-hidden">
                  <motion.div
                    className="h-full bg-primary-500"
                    initial={{ width: 0 }}
                    animate={{ width: idx < currentStep ? '100%' : '0%' }}
                    transition={{ duration: 0.5 }}
                  />
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="text-center">
          <h2 className="text-2xl font-semibold text-dark-text">
            {steps[currentStep].title}
          </h2>
          <p className="text-dark-muted mt-1">{steps[currentStep].description}</p>
        </div>
      </div>

      {/* Step Content */}
      <div className="flex-1 glass-card p-8">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentStep}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.3 }}
            className="space-y-6"
          >
            {/* Step 1: Research Question */}
            {currentStep === 0 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Primary Research Question *
                  </label>
                  <textarea
                    value={formData.research_question}
                    onChange={(e) =>
                      setFormData({ ...formData, research_question: e.target.value })
                    }
                    placeholder="E.g., Are antiviral medications effective for treating COVID-19 in hospitalized adults?"
                    rows={4}
                    className="glass-input"
                  />
                  <p className="text-xs text-dark-muted mt-2">
                    Be specific and focused. A good research question is answerable and relevant.
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Additional Context
                  </label>
                  <textarea
                    value={formData.additional_context}
                    onChange={(e) =>
                      setFormData({ ...formData, additional_context: e.target.value })
                    }
                    placeholder="Any additional context, focus areas, or constraints..."
                    rows={3}
                    className="glass-input"
                  />
                </div>

                <button
                  onClick={handleExpertAdvisory}
                  disabled={!formData.research_question}
                  className="glass-button w-full disabled:opacity-50"
                >
                  💡 Get Expert Recommendations
                </button>

                {useExpert && expertResponse && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="glass-card p-6 bg-primary-500/5 border-primary-500/30"
                  >
                    <h4 className="font-semibold text-primary-400 mb-3">Expert Analysis</h4>
                    <p className="text-sm text-dark-text whitespace-pre-wrap">
                      {expertResponse}
                    </p>
                  </motion.div>
                )}
              </div>
            )}

            {/* Step 2: PICO Elements */}
            {currentStep === 1 && (
              <div className="grid md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Population *
                  </label>
                  <input
                    type="text"
                    value={formData.population}
                    onChange={(e) => setFormData({ ...formData, population: e.target.value })}
                    placeholder="E.g., Hospitalized adults with COVID-19"
                    className="glass-input"
                  />
                  <p className="text-xs text-dark-muted mt-1">
                    Who are the subjects of interest?
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Intervention *
                  </label>
                  <input
                    type="text"
                    value={formData.intervention}
                    onChange={(e) =>
                      setFormData({ ...formData, intervention: e.target.value })
                    }
                    placeholder="E.g., Antiviral medications (remdesivir)"
                    className="glass-input"
                  />
                  <p className="text-xs text-dark-muted mt-1">What is being studied?</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Comparison (Optional)
                  </label>
                  <input
                    type="text"
                    value={formData.comparison}
                    onChange={(e) => setFormData({ ...formData, comparison: e.target.value })}
                    placeholder="E.g., Standard care or placebo"
                    className="glass-input"
                  />
                  <p className="text-xs text-dark-muted mt-1">What is it compared to?</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-dark-text mb-2">
                    Outcome *
                  </label>
                  <input
                    type="text"
                    value={formData.outcome}
                    onChange={(e) => setFormData({ ...formData, outcome: e.target.value })}
                    placeholder="E.g., Mortality rate, recovery time"
                    className="glass-input"
                  />
                  <p className="text-xs text-dark-muted mt-1">What are you measuring?</p>
                </div>
              </div>
            )}

            {/* Step 3: Criteria */}
            {currentStep === 2 && (
              <div className="space-y-6">
                <div className="glass-card p-6 bg-green-500/5 border-green-500/30">
                  <h4 className="font-semibold text-green-400 mb-3">✅ Summary</h4>
                  <div className="space-y-2 text-sm">
                    <p>
                      <span className="text-dark-muted">Question:</span>{' '}
                      <span className="text-dark-text">{formData.research_question}</span>
                    </p>
                    <p>
                      <span className="text-dark-muted">Population:</span>{' '}
                      <span className="text-dark-text">{formData.population}</span>
                    </p>
                    <p>
                      <span className="text-dark-muted">Intervention:</span>{' '}
                      <span className="text-dark-text">{formData.intervention}</span>
                    </p>
                    <p>
                      <span className="text-dark-muted">Outcome:</span>{' '}
                      <span className="text-dark-text">{formData.outcome}</span>
                    </p>
                  </div>
                </div>

                <p className="text-dark-muted text-sm">
                  Optional: You can define detailed inclusion/exclusion criteria in the next step
                  (Search page). For now, we'll use your PICO elements to build the initial search
                  strategy.
                </p>
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Navigation Buttons */}
      <div className="flex justify-between mt-6">
        <button
          onClick={handleBack}
          disabled={currentStep === 0}
          className="glass-button inline-flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <FiArrowLeft />
          <span>Back</span>
        </button>

        <button
          onClick={handleNext}
          disabled={!canProceed()}
          className="glass-button-primary inline-flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <span>{currentStep === steps.length - 1 ? 'Continue to Search' : 'Next'}</span>
          <FiArrowRight />
        </button>
      </div>
    </div>
  );
}
