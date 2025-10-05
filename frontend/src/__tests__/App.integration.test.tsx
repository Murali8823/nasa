import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from '../App';

// Mock fetch for API calls
const mockFetch = jest.fn();
global.fetch = mockFetch;

// Mock Leaflet map component
jest.mock('../components/MapPicker', () => {
  return function MockMapPicker({ onLocationSelect }: any) {
    return (
      <div data-testid="map-picker">
        <button
          onClick={() => onLocationSelect({ lat: 40.7128, lng: -74.0060 })}
          data-testid="select-location"
        >
          Select NYC
        </button>
      </div>
    );
  };
});

// Mock Chart.js components
jest.mock('../components/WeatherChart', () => {
  return function MockWeatherChart() {
    return <div data-testid="weather-chart">Weather Chart</div>;
  };
});

jest.mock('../components/ProbabilityGraph', () => {
  return function MockProbabilityGraph() {
    return <div data-testid="probability-graph">Probability Graph</div>;
  };
});

describe('App Integration Tests', () => {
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

  it('allows location selection and navigation to dashboard', async () => {
    // Mock successful weather data API response
    const mockWeatherResponse = {
      weatherData: {
        temperature: {
          data: [{ timestamp: '2023-01-01T00:00:00Z', temperature: 20.5 }],
          unit: '°C',
          parameter: 'temperature'
        },
        precipitation: {
          data: [{ timestamp: '2023-01-01T00:00:00Z', precipitation: 2.5 }],
          unit: 'mm',
          parameter: 'precipitation'
        },
        windSpeed: {
          data: [{ timestamp: '2023-01-01T00:00:00Z', windSpeed: 12.3 }],
          unit: 'm/s',
          parameter: 'windSpeed'
        },
        airQuality: {
          data: [{ timestamp: '2023-01-01T00:00:00Z', airQualityIndex: 45 }],
          unit: 'AQI',
          parameter: 'airQuality'
        },
        probabilities: {
          highTemperatureProb: 0.35,
          heavyRainProb: 0.22,
          poorAirQualityProb: 0.18,
          highWindProb: 0.41
        }
      }
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockWeatherResponse)
    });

    render(<App />);
    
    // Select a location
    fireEvent.click(screen.getByTestId('select-location'));
    
    // Should show selected location info
    await waitFor(() => {
      expect(screen.getByText('Selected Location')).toBeInTheDocument();
      expect(screen.getByText(/40.712800/)).toBeInTheDocument();
      expect(screen.getByText(/-74.006000/)).toBeInTheDocument();
    });
    
    // Navigate to dashboard
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    // Should show loading state
    expect(screen.getByText('Loading weather data...')).toBeInTheDocument();
    
    // Should navigate to dashboard view
    await waitFor(() => {
      expect(screen.getByText('Weather Dashboard')).toBeInTheDocument();
    });
    
    // Should show weather data components
    expect(screen.getByTestId('weather-chart')).toBeInTheDocument();
    expect(screen.getByTestId('probability-graph')).toBeInTheDocument();
  });

  it('handles API errors gracefully', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    render(<App />);
    
    // Select a location
    fireEvent.click(screen.getByTestId('select-location'));
    
    await waitFor(() => {
      expect(screen.getByText('View Weather Dashboard')).toBeInTheDocument();
    });
    
    // Navigate to dashboard
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/Network error/)).toBeInTheDocument();
    });
    
    // Should still show dashboard with mock data
    expect(screen.getByText('Weather Dashboard')).toBeInTheDocument();
  });

  it('allows navigation between map and dashboard views', async () => {
    render(<App />);
    
    // Start on map view
    expect(screen.getByText('Select Location')).toBeInTheDocument();
    
    // Go to demo dashboard
    fireEvent.click(screen.getByText('Demo Dashboard'));
    
    await waitFor(() => {
      expect(screen.getByText('Weather Dashboard')).toBeInTheDocument();
    });
    
    // Go back to map
    fireEvent.click(screen.getByText('← Back to Map'));
    
    expect(screen.getByText('Select Location')).toBeInTheDocument();
  });

  it('shows chat widget on all views', () => {
    render(<App />);
    
    // Chat widget should be present (assuming it has some identifiable content)
    // This would depend on the actual GeminiChatWidget implementation
    expect(document.querySelector('[data-testid="chat-widget"]') || 
           document.querySelector('.chat-widget') ||
           screen.queryByText(/chat/i)).toBeTruthy();
  });

  it('allows date range modification', () => {
    render(<App />);
    
    const startDateInput = screen.getByLabelText('Start Date');
    const endDateInput = screen.getByLabelText('End Date');
    
    expect(startDateInput).toBeInTheDocument();
    expect(endDateInput).toBeInTheDocument();
    
    // Change date range
    fireEvent.change(startDateInput, { target: { value: '2023-01-01' } });
    fireEvent.change(endDateInput, { target: { value: '2023-01-31' } });
    
    expect(startDateInput).toHaveValue('2023-01-01');
    expect(endDateInput).toHaveValue('2023-01-31');
  });

  it('shows export functionality when weather data is available', async () => {
    render(<App />);
    
    // Go to demo dashboard
    fireEvent.click(screen.getByText('Demo Dashboard'));
    
    await waitFor(() => {
      expect(screen.getByText('Weather Dashboard')).toBeInTheDocument();
    });
    
    // Should show export button
    expect(screen.getByText('Export Data')).toBeInTheDocument();
  });

  it('handles error boundary correctly', () => {
    // Mock console.error to avoid noise in test output
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    
    // Create a component that throws an error
    const ThrowError = () => {
      throw new Error('Test error');
    };
    
    // Mock a component to throw an error
    jest.doMock('../components/MapPicker', () => ThrowError);
    
    render(<App />);
    
    // Error boundary should catch the error and show fallback UI
    // The exact text depends on the ErrorBoundary implementation
    expect(screen.getByText(/Something went wrong/) || 
           screen.getByText(/error/i) ||
           screen.getByText(/⚠️/)).toBeInTheDocument();
    
    consoleSpy.mockRestore();
  });

  it('shows feature cards with correct information', () => {
    render(<App />);
    
    expect(screen.getByText('🗺️ Interactive Maps')).toBeInTheDocument();
    expect(screen.getByText('📊 Weather Analytics')).toBeInTheDocument();
    expect(screen.getByText('🤖 AI Assistant')).toBeInTheDocument();
    expect(screen.getByText('📥 Data Export')).toBeInTheDocument();
  });

  it('shows navigation breadcrumb correctly', () => {
    render(<App />);
    
    expect(screen.getByText('🗺️ Map Selection')).toBeInTheDocument();
    expect(screen.getByText('📊 Weather Dashboard')).toBeInTheDocument();
  });

  it('handles loading states properly', async () => {
    // Mock a delayed API response
    mockFetch.mockImplementation(() => 
      new Promise(resolve => 
        setTimeout(() => resolve({
          ok: true,
          json: () => Promise.resolve({ weatherData: {} })
        }), 100)
      )
    );

    render(<App />);
    
    // Select location and trigger data fetch
    fireEvent.click(screen.getByTestId('select-location'));
    
    await waitFor(() => {
      expect(screen.getByText('View Weather Dashboard')).toBeInTheDocument();
    });
    
    fireEvent.click(screen.getByText('View Weather Dashboard'));
    
    // Should show loading overlay
    expect(screen.getByText('Loading weather data...')).toBeInTheDocument();
    
    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading weather data...')).not.toBeInTheDocument();
    }, { timeout: 2000 });
  });
});