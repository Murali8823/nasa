import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from '../App';

// Mock fetch
const mockFetch = jest.fn();
global.fetch = mockFetch;

// Mock components that might have complex dependencies
jest.mock('../components/MapPicker', () => {
  return function MockMapPicker({ onLocationSelect }: any) {
    return (
      <div data-testid="map-picker">
        <button
          onClick={() => onLocationSelect({ lat: 40.7128, lng: -74.0060 })}
          data-testid="select-location-btn"
        >
          Select NYC
        </button>
      </div>
    );
  };
});

jest.mock('../components/WeatherDashboard', () => {
  return function MockWeatherDashboard({ data, location }: any) {
    return (
      <div data-testid="weather-dashboard">
        <h2>Weather Dashboard</h2>
        <p>Location: {location.name}</p>
        <p>Temperature data points: {data?.temperature?.data?.length || 0}</p>
      </div>
    );
  };
});

jest.mock('../components/GeminiChatWidget', () => {
  return function MockGeminiChatWidget({ onMessageSend, messages }: any) {
    return (
      <div data-testid="chat-widget">
        <div data-testid="messages">
          {messages.map((msg: any) => (
            <div key={msg.id}>{msg.content}</div>
          ))}
        </div>
        <button
          onClick={() => onMessageSend('Test message')}
          data-testid="send-message-btn"
        >
          Send Test Message
        </button>
      </div>
    );
  };
});

describe('App Integration', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockFetch.mockClear();
  });

  it('renders the main application', () => {
    render(<App />);
    
    expect(screen.getByText('NASA Earth Observation AI Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Explore Earth science data with AI-powered insights')).toBeInTheDocument();
  });

  it('shows map view by default', () => {
    render(<App />);
    
    expect(screen.getByText('Select Location')).toBeInTheDocument();
    expect(screen.getByTestId('map-picker')).toBeInTheDocument();
  });

  it('allows location selection and shows location info', async () => {
    render(<App />);
    
    // Select a location
    fireEvent.click(screen.getByTestId('select-location-btn'));
    
    await waitFor(() => {
      expect(screen.getByText('Selected Location')).toBeInTheDocument();
      expect(screen.getByText(/40.712800/)).toBeInTheDocument();
      expect(screen.getByText(/-74.006000/)).toBeInTheDocument();
    });
  });

  it('navigates to dashboard when location is selected', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({
        weatherData: {
          temperature: { data: [], unit: '°C', parameter: 'temperature' },
          precipitation: { data: [], unit: 'mm', parameter: 'precipitation' },
          windSpeed: { data: [], unit: 'm/s', parameter: 'windSpeed' },
          airQuality: { data: [], unit: 'AQI', parameter: 'airQuality' },
          probabilities: {
            highTemperatureProb: 0.3,
            heavyRainProb: 0.2,
            poorAirQualityProb: 0.1,
            highWindProb: 0.4
          }
        }
      })
    });

    render(<App />);
    
    // Select location
    fireEvent.click(screen.getByTestId('select-location-btn'));
    
    // Click view dashboard
    await waitFor(() => {
      expect(screen.getByText('View Weather Dashboard')).toBeInTheDocument();
    });
    
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    await waitFor(() => {
      expect(screen.getByTestId('weather-dashboard')).toBeInTheDocument();
    });
  });

  it('handles API errors gracefully', async () => {
    mockFetch.mockRejectedValueOnce(new Error('API Error'));

    render(<App />);
    
    // Select location
    fireEvent.click(screen.getByTestId('select-location-btn'));
    
    // Click view dashboard
    await waitFor(() => {
      expect(screen.getByText('View Weather Dashboard')).toBeInTheDocument();
    });
    
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    // Should still show dashboard with fallback data
    await waitFor(() => {
      expect(screen.getByTestId('weather-dashboard')).toBeInTheDocument();
    });
  });

  it('allows navigation between views', async () => {
    render(<App />);
    
    // Start on map view
    expect(screen.getByText('Select Location')).toBeInTheDocument();
    
    // Go to demo dashboard
    fireEvent.click(screen.getByText('Demo Dashboard'));
    
    await waitFor(() => {
      expect(screen.getByTestId('weather-dashboard')).toBeInTheDocument();
    });
    
    // Go back to map
    fireEvent.click(screen.getByText('← Back to Map'));
    
    await waitFor(() => {
      expect(screen.getByText('Select Location')).toBeInTheDocument();
    });
  });

  it('integrates chat functionality', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({
        message: 'AI response to test message'
      })
    });

    render(<App />);
    
    // Send a chat message
    fireEvent.click(screen.getByTestId('send-message-btn'));
    
    // Should show user message
    expect(screen.getByText('Test message')).toBeInTheDocument();
    
    // Should get AI response
    await waitFor(() => {
      expect(screen.getByText('AI response to test message')).toBeInTheDocument();
    });
  });

  it('handles chat API errors', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Chat API Error'));

    render(<App />);
    
    // Send a chat message
    fireEvent.click(screen.getByTestId('send-message-btn'));
    
    // Should show user message
    expect(screen.getByText('Test message')).toBeInTheDocument();
    
    // Should show fallback response
    await waitFor(() => {
      expect(screen.getByText(/I understand you're asking about/)).toBeInTheDocument();
    });
  });

  it('shows loading states during data fetching', async () => {
    // Mock a slow API response
    mockFetch.mockImplementationOnce(() => 
      new Promise(resolve => 
        setTimeout(() => resolve({
          ok: true,
          json: () => Promise.resolve({ weatherData: {} })
        }), 100)
      )
    );

    render(<App />);
    
    // Select location and trigger data fetch
    fireEvent.click(screen.getByTestId('select-location-btn'));
    
    await waitFor(() => {
      expect(screen.getByText('View Weather Dashboard')).toBeInTheDocument();
    });
    
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    // Should show loading state
    expect(screen.getByText('Loading weather data...')).toBeInTheDocument();
    
    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading weather data...')).not.toBeInTheDocument();
    }, { timeout: 2000 });
  });

  it('allows date range modification', () => {
    render(<App />);
    
    const startDateInput = screen.getByLabelText('Start Date');
    const endDateInput = screen.getByLabelText('End Date');
    
    // Change date range
    fireEvent.change(startDateInput, { target: { value: '2024-01-01' } });
    fireEvent.change(endDateInput, { target: { value: '2024-01-31' } });
    
    expect(startDateInput).toHaveValue('2024-01-01');
    expect(endDateInput).toHaveValue('2024-01-31');
  });

  it('shows breadcrumb navigation', () => {
    render(<App />);
    
    expect(screen.getByText('🗺️ Map Selection')).toBeInTheDocument();
    expect(screen.getByText('📊 Weather Dashboard')).toBeInTheDocument();
  });

  it('displays feature cards on map view', () => {
    render(<App />);
    
    expect(screen.getByText('🗺️ Interactive Maps')).toBeInTheDocument();
    expect(screen.getByText('📊 Weather Analytics')).toBeInTheDocument();
    expect(screen.getByText('🤖 AI Assistant')).toBeInTheDocument();
    expect(screen.getByText('📥 Data Export')).toBeInTheDocument();
  });
});