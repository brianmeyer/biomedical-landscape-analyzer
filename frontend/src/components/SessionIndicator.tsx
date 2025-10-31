/**
 * Session Indicator Component
 *
 * Shows current session status in the nav bar.
 */

import { useAppStore } from '@/store';
import { FiCheckCircle, FiCircle } from 'react-icons/fi';

export default function SessionIndicator() {
  const { currentSession } = useAppStore();

  if (!currentSession) {
    return (
      <div className="flex items-center space-x-2 text-dark-muted text-sm">
        <FiCircle className="w-4 h-4" />
        <span className="hidden sm:inline">No Session</span>
      </div>
    );
  }

  const stageColors: Record<string, string> = {
    initialization: 'text-gray-400',
    requirements_gathering: 'text-blue-400',
    literature_search: 'text-purple-400',
    landscape_analysis: 'text-green-400',
    data_processing: 'text-yellow-400',
    synthesis: 'text-orange-400',
    completed: 'text-green-400',
  };

  const stageColor = stageColors[currentSession.workflow_stage] || 'text-gray-400';

  return (
    <div className="glass-card px-4 py-2 flex items-center space-x-3">
      <div className={`flex items-center space-x-2 ${stageColor}`}>
        <FiCheckCircle className="w-4 h-4" />
        <span className="text-sm font-medium capitalize hidden sm:inline">
          {currentSession.workflow_stage.replace('_', ' ')}
        </span>
      </div>

      <div className="hidden md:block h-4 w-px bg-glass-border" />

      <div className="hidden md:block text-xs text-dark-muted max-w-[150px] truncate">
        {currentSession.title}
      </div>
    </div>
  );
}
