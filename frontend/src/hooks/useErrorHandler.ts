import { useState, useCallback } from 'react';

interface Error {
  id: string;
  message: string;
  details?: string;
  timestamp: Date;
  retryable?: boolean;
}

interface RetryOperation {
  (operation: () => Promise<void>, operationId: string): Promise<void>;
}

export const useErrorHandler = () => {
  const [errors, setErrors] = useState<Error[]>([]);

  const addError = useCallback((error: any, details?: string, retryable: boolean = true) => {
    const errorId = `error_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const newError: Error = {
      id: errorId,
      message: error.message || error.toString() || 'An unexpected error occurred',
      details: details || error.details,
      timestamp: new Date(),
      retryable
    };

    setErrors(prev => [newError, ...prev]);
    
    // Auto-dismiss after 10 seconds
    setTimeout(() => {
      setErrors(prev => prev.filter(e => e.id !== errorId));
    }, 10000);
  }, []);

  const clearError = useCallback((errorId: string) => {
    setErrors(prev => prev.filter(error => error.id !== errorId));
  }, []);

  const clearAllErrors = useCallback(() => {
    setErrors([]);
  }, []);

  const retryOperation: RetryOperation = useCallback(async (operation, operationId) => {
    try {
      await operation();
      // Clear any existing errors for this operation
      setErrors(prev => prev.filter(error => !error.details?.includes(operationId)));
    } catch (error: any) {
      addError(error, `Operation: ${operationId}`, true);
      throw error;
    }
  }, [addError]);

  return {
    errors,
    addError,
    clearError,
    clearAllErrors,
    retryOperation
  };
};