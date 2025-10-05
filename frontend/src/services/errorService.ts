/**
 * Comprehensive error handling service for the NASA Earth Dashboard
 */

export interface AppError {
  id: string;
  type: 'network' | 'api' | 'validation' | 'auth' | 'unknown';
  message: string;
  details?: string;
  timestamp: Date;
  retryable: boolean;
  userMessage: string;
  technicalMessage?: string;
}

export interface RetryConfig {
  maxAttempts: number;
  baseDelay: number;
  maxDelay: number;
  backoffFactor: number;
}

class ErrorService {
  private errors: Map<string, AppError> = new Map();
  private errorListeners: ((error: AppError) => void)[] = [];
  private retryAttempts: Map<string, number> = new Map();

  private defaultRetryConfig: RetryConfig = {
    maxAttempts: 3,
    baseDelay: 1000,
    maxDelay: 10000,
    backoffFactor: 2
  };

  /**
   * Create a standardized error object
   */
  createError(
    type: AppError['type'],
    message: string,
    details?: string,
    retryable: boolean = false
  ): AppError {
    const id = `error_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const error: AppError = {
      id,
      type,
      message,
      details,
      timestamp: new Date(),
      retryable,
      userMessage: this.getUserFriendlyMessage(type, message),
      technicalMessage: details
    };

    this.errors.set(id, error);
    this.notifyListeners(error);
    
    return error;
  }

  /**
   * Handle different types of errors and create appropriate error objects
   */
  handleError(error: any, context?: string): AppError {
    console.error('Error occurred:', error, 'Context:', context);

    // Network errors
    if (error instanceof TypeError && error.message.includes('fetch')) {
      return this.createError(
        'network',
        'Network connection failed',
        `Failed to connect to server. ${context || ''}`,
        true
      );
    }

    // API errors
    if (error.response) {
      const status = error.response.status;
      const statusText = error.response.statusText || 'Unknown error';
      
      if (status >= 500) {
        return this.createError(
          'api',
          'Server error occurred',
          `Server returned ${status}: ${statusText}. ${context || ''}`,
          true
        );
      } else if (status === 429) {
        return this.createError(
          'api',
          'Too many requests',
          `Rate limit exceeded. Please wait before trying again. ${context || ''}`,
          true
        );
      } else if (status >= 400) {
        return this.createError(
          'api',
          'Request failed',
          `Client error ${status}: ${statusText}. ${context || ''}`,
          false
        );
      }
    }

    // Validation errors
    if (error.name === 'ValidationError' || error.message.includes('validation')) {
      return this.createError(
        'validation',
        'Invalid input provided',
        error.message,
        false
      );
    }

    // Authentication errors
    if (error.message.includes('auth') || error.message.includes('unauthorized')) {
      return this.createError(
        'auth',
        'Authentication required',
        error.message,
        false
      );
    }

    // Generic error
    return this.createError(
      'unknown',
      error.message || 'An unexpected error occurred',
      `${error.stack || error.toString()}. ${context || ''}`,
      true
    );
  }

  /**
   * Get user-friendly error messages
   */
  private getUserFriendlyMessage(type: AppError['type'], message: string): string {
    switch (type) {
      case 'network':
        return 'Unable to connect to the server. Please check your internet connection and try again.';
      case 'api':
        if (message.includes('rate limit') || message.includes('429')) {
          return 'Too many requests. Please wait a moment before trying again.';
        }
        if (message.includes('500') || message.includes('server')) {
          return 'Our servers are experiencing issues. Please try again in a few minutes.';
        }
        return 'There was a problem with your request. Please try again.';
      case 'validation':
        return 'Please check your input and try again.';
      case 'auth':
        return 'Authentication is required to access this feature.';
      default:
        return 'Something went wrong. Please try again or contact support if the problem persists.';
    }
  }

  /**
   * Retry a failed operation with exponential backoff
   */
  async retryOperation<T>(
    operation: () => Promise<T>,
    errorId: string,
    config: Partial<RetryConfig> = {}
  ): Promise<T> {
    const retryConfig = { ...this.defaultRetryConfig, ...config };
    const currentAttempts = this.retryAttempts.get(errorId) || 0;

    if (currentAttempts >= retryConfig.maxAttempts) {
      throw new Error(`Maximum retry attempts (${retryConfig.maxAttempts}) exceeded for operation ${errorId}`);
    }

    try {
      const result = await operation();
      this.retryAttempts.delete(errorId); // Reset on success
      return result;
    } catch (error) {
      const newAttempts = currentAttempts + 1;
      this.retryAttempts.set(errorId, newAttempts);

      if (newAttempts >= retryConfig.maxAttempts) {
        this.retryAttempts.delete(errorId);
        throw error;
      }

      // Calculate delay with exponential backoff
      const delay = Math.min(
        retryConfig.baseDelay * Math.pow(retryConfig.backoffFactor, currentAttempts),
        retryConfig.maxDelay
      );

      console.log(`Retrying operation ${errorId} in ${delay}ms (attempt ${newAttempts}/${retryConfig.maxAttempts})`);
      
      await new Promise(resolve => setTimeout(resolve, delay));
      return this.retryOperation(operation, errorId, config);
    }
  }

  /**
   * Clear a specific error
   */
  clearError(errorId: string): void {
    this.errors.delete(errorId);
    this.retryAttempts.delete(errorId);
  }

  /**
   * Clear all errors
   */
  clearAllErrors(): void {
    this.errors.clear();
    this.retryAttempts.clear();
  }

  /**
   * Get all current errors
   */
  getAllErrors(): AppError[] {
    return Array.from(this.errors.values());
  }

  /**
   * Get a specific error by ID
   */
  getError(errorId: string): AppError | undefined {
    return this.errors.get(errorId);
  }

  /**
   * Subscribe to error notifications
   */
  onError(listener: (error: AppError) => void): () => void {
    this.errorListeners.push(listener);
    
    // Return unsubscribe function
    return () => {
      const index = this.errorListeners.indexOf(listener);
      if (index > -1) {
        this.errorListeners.splice(index, 1);
      }
    };
  }

  /**
   * Notify all listeners of a new error
   */
  private notifyListeners(error: AppError): void {
    this.errorListeners.forEach(listener => {
      try {
        listener(error);
      } catch (err) {
        console.error('Error in error listener:', err);
      }
    });
  }

  /**
   * Check if an error is retryable
   */
  isRetryable(errorId: string): boolean {
    const error = this.errors.get(errorId);
    return error?.retryable || false;
  }

  /**
   * Get retry attempts for an operation
   */
  getRetryAttempts(errorId: string): number {
    return this.retryAttempts.get(errorId) || 0;
  }

  /**
   * Log error for debugging and monitoring
   */
  logError(error: AppError, additionalContext?: any): void {
    const logData = {
      error,
      context: additionalContext,
      userAgent: navigator.userAgent,
      url: window.location.href,
      timestamp: new Date().toISOString()
    };

    // In production, this would send to a logging service
    console.error('Error logged:', logData);
    
    // Could integrate with services like Sentry, LogRocket, etc.
    // Example: Sentry.captureException(error, { extra: logData });
  }
}

// Create singleton instance
export const errorService = new ErrorService();

// Export utility functions
export const createError = errorService.createError.bind(errorService);
export const handleError = errorService.handleError.bind(errorService);
export const retryOperation = errorService.retryOperation.bind(errorService);
export const clearError = errorService.clearError.bind(errorService);
export const clearAllErrors = errorService.clearAllErrors.bind(errorService);