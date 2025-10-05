import { useState, useCallback } from 'react';

interface SuccessMessage {
  id: string;
  title: string;
  message?: string;
  timestamp: Date;
  duration?: number;
}

interface NotificationOptions {
  duration?: number;
}

export const useNotifications = () => {
  const [successMessages, setSuccessMessages] = useState<SuccessMessage[]>([]);

  const addSuccessMessage = useCallback((
    title: string, 
    message?: string, 
    options: NotificationOptions = {}
  ) => {
    const messageId = `success_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const newMessage: SuccessMessage = {
      id: messageId,
      title,
      message,
      timestamp: new Date(),
      duration: options.duration || 5000
    };

    setSuccessMessages(prev => [newMessage, ...prev]);
    
    // Auto-dismiss after specified duration
    setTimeout(() => {
      setSuccessMessages(prev => prev.filter(msg => msg.id !== messageId));
    }, newMessage.duration);
  }, []);

  const dismissSuccessMessage = useCallback((messageId: string) => {
    setSuccessMessages(prev => prev.filter(msg => msg.id !== messageId));
  }, []);

  const clearAllSuccessMessages = useCallback(() => {
    setSuccessMessages([]);
  }, []);

  return {
    successMessages,
    addSuccessMessage,
    dismissSuccessMessage,
    clearAllSuccessMessages
  };
};