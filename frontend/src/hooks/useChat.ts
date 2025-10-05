import { useState, useCallback } from 'react';
import { ChatMessage, WeatherData } from '../types';
import { chatService } from '../services/chatService';

interface UseChatOptions {
  weatherContext?: WeatherData;
  maxMessages?: number;
}

interface UseChatReturn {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  sendMessage: (content: string) => Promise<void>;
  clearMessages: () => void;
  clearError: () => void;
}

export const useChat = (options: UseChatOptions = {}): UseChatReturn => {
  const { weatherContext, maxMessages = 50 } = options;
  
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const addMessage = useCallback((message: ChatMessage) => {
    setMessages(prev => {
      const newMessages = [...prev, message];
      // Keep only the most recent messages to prevent memory issues
      return newMessages.slice(-maxMessages);
    });
  }, [maxMessages]);

  const sendMessage = useCallback(async (content: string) => {
    if (!content.trim()) return;

    // Clear any previous errors
    setError(null);

    // Add user message
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      content: content.trim(),
      sender: 'user',
      timestamp: new Date(),
      context: weatherContext
    };

    addMessage(userMessage);
    setIsLoading(true);

    try {
      // Get conversation history (last 10 messages for context)
      const recentMessages = messages.slice(-10);
      
      // Send to AI service
      const response = await chatService.sendMessage(
        content.trim(),
        weatherContext,
        recentMessages
      );

      if (response.success) {
        // Add AI response
        const aiMessage: ChatMessage = {
          id: `ai-${Date.now()}`,
          content: response.message,
          sender: 'assistant',
          timestamp: new Date()
        };

        addMessage(aiMessage);

        // Add suggestions as a follow-up if provided
        if (response.suggestions && response.suggestions.length > 0) {
          const suggestionsText = `💡 You might also want to ask:\n${response.suggestions.map(s => `• ${s}`).join('\n')}`;
          const suggestionsMessage: ChatMessage = {
            id: `suggestions-${Date.now()}`,
            content: suggestionsText,
            sender: 'assistant',
            timestamp: new Date()
          };
          
          // Add suggestions after a short delay
          setTimeout(() => addMessage(suggestionsMessage), 1000);
        }
      } else {
        throw new Error('AI service returned an error response');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An unexpected error occurred';
      setError(errorMessage);

      // Add error message to chat
      const errorChatMessage: ChatMessage = {
        id: `error-${Date.now()}`,
        content: `❌ ${errorMessage}`,
        sender: 'assistant',
        timestamp: new Date()
      };

      addMessage(errorChatMessage);
    } finally {
      setIsLoading(false);
    }
  }, [messages, weatherContext, addMessage]);

  const clearMessages = useCallback(() => {
    setMessages([]);
    setError(null);
  }, []);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
    clearError
  };
};