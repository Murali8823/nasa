// Test file for WeatherCards component
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import WeatherCards from '../WeatherCards';
import { WeatherData, LocationInfo, DateRange } from '../../types';

describe('WeatherCards Component', () => {
  const mockLocation: LocationInfo = {
    latitude: 40.7128,
    longitude: -74.0060,
    name: 'New York, NY'
  };

  const mockDateRange: DateRange = {
    startDate: new Date('2023-01-01'),
    endDate: new Date('2023-01-31')
  };

  const mockWeatherData: WeatherData = {
    temperature: {
      data: [
        { timestamp: new Date('2023-01-01'), temperature: 20 },
        { timestamp: new Date('2023-01-02'), temperature: 22 }
      ],
      unit: '°C',
      parameter: 'temperature'
    },
    precipitation: {
      data: [
        { timestamp: new Date('2023-01-01'), precipitation: 5 },
        { timestamp: new Date('2023-01-02'), precipitation: 3 }
      ],
      unit: 'mm',
      parameter: 'precipitation'
    },
    windSpeed: {
      data: [
        { timestamp: new Date('2023-01-01'), windSpeed: 10 },
        { timestamp: new Date('2023-01-02'), windSpeed: 12 }
      ],
      unit: 'm/s',
      parameter: 'windSpeed'
    },
    airQuality: {
      data: [
        { timestamp: new Date('2023-01-01'), airQualityIndex: 50 },
        { timestamp: new Date('2023-01-02'), airQualityIndex: 60 }
      ],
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

  test('renders weather summary with location info', () => {
    render(
      <WeatherCards
        data={mockWeatherData}
        location={mockLocation}
        dateRange={mockDateRange}
      />
    );

    expect(screen.getByText('Weather Summary')).toBeInTheDocument();
    expect(screen.getByText(/New York, NY/)).toBeInTheDocument();
  });

  test('displays weather cards with correct values', () => {
    render(
      <WeatherCards
        data={mockWeatherData}
        location={mockLocation}
        dateRange={mockDateRange}
      />
    );

    expect(screen.getByText('Temperature')).toBeInTheDocument();
    expect(screen.getByText('Precipitation')).toBeInTheDocument();
    expect(screen.getByText('Wind Speed')).toBeInTheDocument();
    expect(screen.getByText('Air Quality')).toBeInTheDocument();
  });

  test('shows loading state', () => {
    render(
      <WeatherCards
        data={mockWeatherData}
        location={mockLocation}
        dateRange={mockDateRange}
        loading={true}
      />
    );

    const loadingElements = screen.getAllByRole('generic');
    expect(loadingElements.some(el => el.classList.contains('animate-pulse'))).toBe(true);
  });

  test('displays error message', () => {
    const errorMessage = 'Failed to load weather data';
    render(
      <WeatherCards
        data={mockWeatherData}
        location={mockLocation}
        dateRange={mockDateRange}
        error={errorMessage}
      />
    );

    expect(screen.getByText(errorMessage)).toBeInTheDocument();
    expect(screen.getByText('⚠️')).toBeInTheDocument();
  });

  test('displays probability metrics', () => {
    render(
      <WeatherCards
        data={mockWeatherData}
        location={mockLocation}
        dateRange={mockDateRange}
      />
    );

    expect(screen.getByText('Risk Analysis')).toBeInTheDocument();
    expect(screen.getByText('30.0%')).toBeInTheDocument(); // High temperature prob
    expect(screen.getByText('20.0%')).toBeInTheDocument(); // Heavy rain prob
    expect(screen.getByText('10.0%')).toBeInTheDocument(); // Poor air quality prob
    expect(screen.getByText('40.0%')).toBeInTheDocument(); // High wind prob
  });
});