import React from 'react';
import { GeminiChatWidget } from './';
import { ChatMessage, WeatherData, LocationInfo } from '../types';

interface MobileChatModalProps {
  isOpen: boolean;
  onClose: () => void;
  messages: ChatMessage[];
  onMessageSend: (message: string) => void;
  loading?: boolean;
  weatherContext?: WeatherData;
  locationInfo?: LocationInfo;
}

const MobileChatModal: React.FC<MobileChatModalProps> = ({
  isOpen,
  onClose,
  messages,
  onMessageSend,
  loading = false,
  weatherContext,
  locationInfo
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 md:hidden">
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-black/80 backdrop-blur-sm"
        onClick={onClose}
      />
      
      {/* Modal Content */}
      <div className="relative h-full flex flex-col bg-slate-900">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-700">
          <h2 className="text-lg font-semibold text-white">AI Assistant</h2>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-slate-700 transition-colors text-slate-400 hover:text-white"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        {/* Chat Content */}
        <div className="flex-1 min-h-0">
          <GeminiChatWidget
            messages={messages}
            onMessageSend={onMessageSend}
            loading={loading}
            weatherContext={weatherContext}
          />
        </div>
        
        {/* Context Info */}
        {(weatherContext || locationInfo) && (
          <div className="p-4 border-t border-slate-700 bg-slate-800/50">
            <div className="text-xs text-slate-400 space-y-1">
              {locationInfo && (
                <div>📍 {locationInfo.name || `${locationInfo.latitude.toFixed(4)}, ${locationInfo.longitude.toFixed(4)}`}</div>
              )}
              {weatherContext && (
                <div>🌡️ Weather data available for AI context</div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default MobileChatModal;