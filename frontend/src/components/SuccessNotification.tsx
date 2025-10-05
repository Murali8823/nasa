import React from 'react';

interface SuccessMessage {
  id: string;
  title: string;
  message?: string;
  timestamp: Date;
  duration?: number;
}

interface SuccessNotificationProps {
  messages: SuccessMessage[];
  onDismiss: (messageId: string) => void;
  position?: 'top-left' | 'top-right' | 'top-center' | 'bottom-left' | 'bottom-right' | 'bottom-center';
}

const SuccessNotification: React.FC<SuccessNotificationProps> = ({
  messages,
  onDismiss,
  position = 'top-center'
}) => {
  if (messages.length === 0) return null;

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
        {messages.map((message) => (
          <div
            key={message.id}
            className="group relative bg-gradient-to-r from-green-50 to-emerald-50 border border-green-200 rounded-2xl p-4 shadow-xl backdrop-blur-sm animate-slide-in-down"
          >
            <div className="absolute inset-0 bg-gradient-to-r from-green-100/50 to-emerald-100/50 rounded-2xl"></div>
            <div className="relative z-10">
              <div className="flex items-start gap-3">
                <div className="p-2 bg-gradient-to-br from-green-500 to-emerald-500 rounded-xl shadow-lg flex-shrink-0">
                  <span className="text-white text-lg">✅</span>
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-semibold text-green-800 mb-1">{message.title}</h4>
                  {message.message && (
                    <p className="text-green-700 text-sm mb-2">{message.message}</p>
                  )}
                  <button
                    onClick={() => onDismiss(message.id)}
                    className="px-3 py-1 bg-green-100 hover:bg-green-200 text-green-700 text-xs font-medium rounded-lg transition-colors"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SuccessNotification;