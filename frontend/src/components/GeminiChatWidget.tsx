import { useState, useRef, useEffect } from 'react';
import { GeminiChatProps, ChatMessage, WeatherData } from '../types';
import { useChat } from '../hooks/useChat';

interface MessageBubbleProps {
  message: ChatMessage;
  isTyping?: boolean;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message, isTyping = false }) => {
  const isUser = message.sender === 'user';
  
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}>
      <div className={`max-w-md px-4 py-2 rounded-lg ${
        isUser 
          ? 'bg-primary text-white' 
          : 'bg-surface text-text-primary'
      }`}>
        {!isUser && (
          <div className="flex items-center mb-1">
            <span className="text-sm font-medium">🤖 AI Assistant</span>
          </div>
        )}
        
        <div className="text-sm">
          {isTyping ? (
            <div className="flex items-center space-x-1">
              <div className="flex space-x-1">
                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
              </div>
              <span className="text-xs text-gray-500 ml-2">AI is thinking...</span>
            </div>
          ) : (
            <div className="whitespace-pre-wrap">{message.content}</div>
          )}
        </div>
        
        <div className={`text-xs mt-1 ${isUser ? 'text-blue-100' : 'text-text-secondary'}`}>
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    </div>
  );
};

interface SuggestedQuestionsProps {
  onQuestionSelect: (question: string) => void;
  weatherContext?: WeatherData;
}

const SuggestedQuestions: React.FC<SuggestedQuestionsProps> = ({ onQuestionSelect, weatherContext }) => {
  const getContextualQuestions = () => {
    if (!weatherContext) {
      return [
        "What weather data can you help me analyze?",
        "How do you interpret weather patterns?",
        "What are the key weather metrics to monitor?",
        "Can you explain weather probability calculations?"
      ];
    }

    const questions = [
      "What does this weather data tell us about the location?",
      "Are there any concerning weather patterns I should know about?",
      "How do the probability metrics affect daily planning?",
      "What's the trend in temperature over this period?"
    ];

    // Add specific questions based on high probabilities
    if (weatherContext.probabilities.highTemperatureProb > 0.5) {
      questions.push("Why is there a high temperature risk?");
    }
    if (weatherContext.probabilities.heavyRainProb > 0.5) {
      questions.push("What should I know about the heavy rain probability?");
    }
    if (weatherContext.probabilities.poorAirQualityProb > 0.5) {
      questions.push("How concerning is the air quality forecast?");
    }

    return questions.slice(0, 4); // Limit to 4 questions
  };

  const questions = getContextualQuestions();

  return (
    <div className="mb-4">
      <div className="text-xs text-text-secondary mb-2">💡 Suggested questions:</div>
      <div className="flex flex-wrap gap-2">
        {questions.map((question, index) => (
          <button
            key={index}
            onClick={() => onQuestionSelect(question)}
            className="text-xs px-3 py-1 bg-primary/10 text-primary rounded-full hover:bg-primary/20 transition-colors"
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  );
};

const GeminiChatWidget: React.FC<GeminiChatProps> = ({
  weatherContext,
  onMessageSend,
  messages: externalMessages,
  loading: externalLoading = false,
  error: externalError
}) => {
  const [inputMessage, setInputMessage] = useState('');
  const [isExpanded, setIsExpanded] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Use internal chat management if no external messages provided
  const {
    messages: internalMessages,
    isLoading: internalLoading,
    error: internalError,
    sendMessage: internalSendMessage
  } = useChat({ weatherContext });

  // Use external or internal state
  const messages = externalMessages || internalMessages;
  const loading = externalLoading || internalLoading;
  const error = externalError || internalError;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  useEffect(() => {
    if (isExpanded && inputRef.current) {
      inputRef.current.focus();
    }
  }, [isExpanded]);

  const handleSendMessage = async () => {
    if (!inputMessage.trim()) return;

    const messageContent = inputMessage.trim();
    setInputMessage('');

    // Use external or internal message handler
    if (onMessageSend) {
      onMessageSend(messageContent);
    } else {
      await internalSendMessage(messageContent);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleQuestionSelect = (question: string) => {
    setInputMessage(question);
    if (inputRef.current) {
      inputRef.current.focus();
    }
  };

  if (!isExpanded) {
    return (
      <div className="fixed bottom-4 right-4 z-50">
        <button
          onClick={() => setIsExpanded(true)}
          className="bg-primary hover:bg-primary/90 text-white rounded-full p-4 shadow-lg transition-all duration-200 hover:scale-105"
        >
          <div className="flex items-center space-x-2">
            <span className="text-xl">🤖</span>
            <span className="inline text-sm font-medium">Ask AI</span>
          </div>
          {messages.length > 0 && (
            <div className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
              {messages.length > 9 ? '9+' : messages.length}
            </div>
          )}
        </button>
      </div>
    );
  }

  return (
    <div className="fixed bottom-4 right-4 z-50 w-96 bg-surface rounded-lg shadow-xl border border-border">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-border bg-primary text-white rounded-t-lg">
        <div className="flex items-center space-x-2">
          <span className="text-xl">🤖</span>
          <div>
            <div className="font-medium">AI Weather Assistant</div>
            <div className="text-xs text-blue-100">
              {weatherContext ? 'Analyzing your weather data' : 'Ready to help'}
            </div>
          </div>
        </div>
        <button
          onClick={() => setIsExpanded(false)}
          className="text-blue-100 hover:text-white transition-colors"
        >
          ✕
        </button>
      </div>

      {/* Messages */}
      <div className="h-80 overflow-y-auto p-4 bg-background">
        {messages.length === 0 ? (
          <div className="text-center text-text-secondary mt-8">
            <div className="text-4xl mb-2">👋</div>
            <div className="text-sm">
              Hi! I'm your AI weather assistant. I can help you understand weather patterns, 
              analyze data, and answer questions about meteorological conditions.
            </div>
            {weatherContext && (
              <div className="mt-3 text-xs bg-primary/10 text-primary p-2 rounded">
                I can see you have weather data loaded. Feel free to ask me about it!
              </div>
            )}
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            {loading && (
              <MessageBubble
                message={{
                  id: 'typing',
                  content: '',
                  sender: 'assistant',
                  timestamp: new Date()
                }}
                isTyping={true}
              />
            )}
          </>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Questions */}
      {messages.length === 0 && (
        <div className="px-4 py-2 border-t border-border">
          <SuggestedQuestions 
            onQuestionSelect={handleQuestionSelect}
            weatherContext={weatherContext}
          />
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="px-4 py-2 bg-red-50 border-t border-red-200">
          <div className="text-sm text-red-700 flex items-center">
            <span className="mr-2">⚠️</span>
            {error}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="p-4 border-t border-border bg-surface rounded-b-lg">
        <div className="flex space-x-2">
          <input
            ref={inputRef}
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask about weather patterns, risks, or data..."
            className="flex-1 px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-primary text-sm"
            disabled={loading}
          />
          <button
            onClick={handleSendMessage}
            disabled={!inputMessage.trim() || loading}
            className="px-4 py-2 bg-primary text-white rounded-md hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? (
              <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            ) : (
              '📤'
            )}
          </button>
        </div>
        
        <div className="mt-2 text-xs text-text-secondary">
          Press Enter to send • Shift+Enter for new line
        </div>
      </div>
    </div>
  );
};

export default GeminiChatWidget;