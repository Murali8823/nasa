import React from 'react';

interface Error {
  id: string;
  message: string;
  details?: string;
  timestamp: Date;
  retryable?: boolean;
}

interface ErrorNotificationProps {
  errors: Error[];
  onDismiss: (errorId: string) => void;
  onRetry?: (errorId: string) => void;
  onClearAll?: () => void;
  position?: 'top-left' | 'top-right' | 'top-center' | 'bottom-left' | 'bottom-right' | 'bottom-center';
}

const ErrorNotification: React.FC<ErrorNotificationProps> = ({
  errors,
  onDismiss,
  onRetry,
  onClearAll,
  position = 'top-right'
}) => {
  if (errors.length === 0) return null;

  const positionClasses = {
    'top-left': 'top-4 left-4',
    'top-right': 'top-4 right-4',
    'top-center': 'top-4 left-1/2 transform -translate-x-1/2',
    'bottom-left': 'bottom-4 left-4',
    'bottom-right': 'bottom-4 right-4',
    'bottom-center': 'bottom-4 left-1/2 transform -translate-x-1/2'
  };

  return (
    <div className={`fixed z-50 ${positionClasses[position]} max-w-sm w-full`}>
      <div className="space-y-3">
        {errors.map((error) => (
          <div
            key={error.id}
            className="group relative bg-gradient-to-r from-red-50 to-pink-50 border border-red-200 rounded-2xl p-4 shadow-xl backdrop-blur-sm animate-slide-in-right"
          >
            <div className="absolute inset-0 bg-gradient-to-r from-red-100/50 to-pink-100/50 rounded-2xl"></div>
            <div className="relative z-10">
              <div className="flex items-start gap-3">
                <div className="p-2 bg-gradient-to-br from-red-500 to-pink-500 rounded-xl shadow-lg flex-shrink-0">
                  <span className="text-white text-lg">⚠️</span>
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-semibold text-red-800 mb-1">Error</h4>
                  <p className="text-red-700 text-sm mb-2">{error.message}</p>
                  {error.details && (
                    <p className="text-red-600 text-xs opacity-80">{error.details}</p>
                  )}
                  <div className="flex items-center gap-2 mt-3">
                    {error.retryable && onRetry && (
                      <button
                        onClick={() => onRetry(error.id)}
                        className="px-3 py-1 bg-red-100 hover:bg-red-200 text-red-700 text-xs font-medium rounded-lg transition-colors"
                      >
                        Retry
                      </button>
                    )}
                    <button
                      onClick={() => onDismiss(error.id)}
                      className="px-3 py-1 bg-red-100 hover:bg-red-200 text-red-700 text-xs font-medium rounded-lg transition-colors"
                    >
                      Dismiss
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        ))}
        
        {errors.length > 1 && onClearAll && (
          <button
            onClick={onClearAll}
            className="w-full px-4 py-2 bg-red-100 hover:bg-red-200 text-red-700 text-sm font-medium rounded-xl transition-colors"
          >
            Clear All Errors
          </button>
        )}
      </div>
    </div>
  );
};

export default ErrorNotification;