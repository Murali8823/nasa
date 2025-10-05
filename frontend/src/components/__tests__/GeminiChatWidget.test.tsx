// Test file for GeminiChatWidget component
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import GeminiChatWidget from '../GeminiChatWidget';
import { ChatMessage, WeatherData } from '../../types';

// Mock the chat service
jest.mock('../../services/chatService', () => ({
  chatService: {
    sendMessage: jest.fn()
  }
}));

// Mock the useChat hook
jest.mock('../../hooks/useChat', () => ({
  useChat: () => ({
    messages: [],
    isLoading: false,
    error: null,
    sendMessage: jest.fn(),
    clearMessages: jest.fn(),
    clearError: jest.fn()
  })
}));

describe('GeminiChatWidget Component', () => {
  const mockOnMessageSend = jest.fn();
  
  const mockMessages: ChatMessage[] = [
    {
      id: '1',
      content: 'Hello, can you help me with weather data?',
      sender: 'user',
      timestamp: new Date('2023-01-01T10:00:00Z')
    },
    {
      id: '2',
      content: 'Of course! I can help you analyze weather patterns and data.',
      sender: 'assistant',
      timestamp: new Date('2023-01-01T10:00:30Z')
    }
  ];

  const mockWeatherData: WeatherData = {
    temperature: {
      data: [{ timestamp: new Date(), temperature: 20 }],
      unit: '°C',
      parameter: 'temperature'
    },
    precipitation: {
      data: [{ timestamp: new Date(), precipitation: 5 }],
      unit: 'mm',
      parameter: 'precipitation'
    },
    windSpeed: {
      data: [{ timestamp: new Date(), windSpeed: 10 }],
      unit: 'm/s',
      parameter: 'windSpeed'
    },
    airQuality: {
      data: [{ timestamp: new Date(), airQualityIndex: 50 }],
      unit: 'AQI',
      parameter: 'airQuality'
    },
    probabilities: {
      highTemperatureProb: 0.3,
      heavyRainProb: 0.2,
      poorAirQualityProb: 0.1,
      highWindProb: 0.4
    }
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders collapsed chat button initially', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    expect(screen.getByText('🤖')).toBeInTheDocument();
    expect(screen.getByText('Ask AI')).toBeInTheDocument();
  });

  test('expands when chat button is clicked', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText('AI Weather Assistant')).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Ask about weather patterns/)).toBeInTheDocument();
  });

  test('displays welcome message when no messages', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText(/Hi! I'm your AI weather assistant/)).toBeInTheDocument();
  });

  test('displays messages correctly', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={mockMessages}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText('Hello, can you help me with weather data?')).toBeInTheDocument();
    expect(screen.getByText('Of course! I can help you analyze weather patterns and data.')).toBeInTheDocument();
  });

  test('shows suggested questions when no messages and weather context', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
        weatherContext={mockWeatherData}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText('💡 Suggested questions:')).toBeInTheDocument();
    expect(screen.getByText(/What does this weather data tell us/)).toBeInTheDocument();
  });

  test('handles message input and sending', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    const input = screen.getByPlaceholderText(/Ask about weather patterns/);
    const sendButton = screen.getByText('📤');

    fireEvent.change(input, { target: { value: 'Test message' } });
    fireEvent.click(sendButton);

    expect(mockOnMessageSend).toHaveBeenCalledWith('Test message');
  });

  test('handles Enter key to send message', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    const input = screen.getByPlaceholderText(/Ask about weather patterns/);

    fireEvent.change(input, { target: { value: 'Test message' } });
    fireEvent.keyPress(input, { key: 'Enter', code: 'Enter' });

    expect(mockOnMessageSend).toHaveBeenCalledWith('Test message');
  });

  test('shows loading state', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={mockMessages}
        loading={true}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText('AI is thinking...')).toBeInTheDocument();
  });

  test('displays error message', () => {
    const errorMessage = 'Failed to connect to AI service';
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
        error={errorMessage}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
    expect(screen.getByText('⚠️')).toBeInTheDocument();
  });

  test('collapses when close button is clicked', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
      />
    );

    // Expand first
    fireEvent.click(screen.getByText('Ask AI'));
    expect(screen.getByText('AI Weather Assistant')).toBeInTheDocument();

    // Then collapse
    fireEvent.click(screen.getByText('✕'));
    expect(screen.queryByText('AI Weather Assistant')).not.toBeInTheDocument();
    expect(screen.getByText('Ask AI')).toBeInTheDocument();
  });

  test('shows message count badge when collapsed with messages', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={mockMessages}
      />
    );

    expect(screen.getByText('2')).toBeInTheDocument();
  });

  test('handles suggested question selection', () => {
    render(
      <GeminiChatWidget
        onMessageSend={mockOnMessageSend}
        messages={[]}
        weatherContext={mockWeatherData}
      />
    );

    fireEvent.click(screen.getByText('Ask AI'));
    
    const suggestionButton = screen.getByText(/What does this weather data tell us/);
    fireEvent.click(suggestionButton);

    const input = screen.getByPlaceholderText(/Ask about weather patterns/) as HTMLInputElement;
    expect(input.value).toContain('What does this weather data tell us');
  });
});