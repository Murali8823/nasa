// Test file for WeatherChart component
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import WeatherChart from '../WeatherChart';
import { WeatherData } from '../../types';

// Mock Chart.js components
jest.mock('react-chartjs-2', () => ({
  Line: ({ data, options }: any) => (
    <div data-testid="line-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Line Chart
    </div>
  ),
  Bar: ({ data, options }: any) => (
    <div data-testid="bar-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Bar Chart
    </div>
  ),
}));

// Mock Chart.js
jest.mock('chart.js', () => ({
  Chart: {
    register: jest.fn(),
  },
  CategoryScale: {},
  LinearScale: {},
  PointElement: {},
  LineElement: {},
  BarElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
  TimeScale: {},
}));

// Mock chartjs-adapter-date-fns
jest.mock('chartjs-adapter-date-fns', () => ({}));

describe('WeatherChart Component', () => {
  const mockWeatherData: WeatherData = {
    temperature: {
      data: [
        { timestamp: new Date('2023-01-01'), temperature: 20 },
        { timestamp: new Date('2023-01-02'), temperature: 22 },
        { timestamp: new Date('2023-01-03'), temperature: 18 }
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

  test('renders line chart by default', () => {
    render(
      <WeatherChart
        data={mockWeatherData}
        parameter="temperature"
      />
    );

    expect(screen.getByTestId('line-chart')).toBeInTheDocument();
    expect(screen.getByText('Line Chart')).toBeInTheDocument();
  });

  test('renders bar chart when specified', () => {
    render(
      <WeatherChart
        data={mockWeatherData}
        parameter="temperature"
        chartType="bar"
      />
    );

    expect(screen.getByTestId('bar-chart')).toBeInTheDocument();
    expect(screen.getByText('Bar Chart')).toBeInTheDocument();
  });

  test('shows no data message when data is empty', () => {
    const emptyData: WeatherData = {
      ...mockWeatherData,
      temperature: {
        data: [],
        unit: '°C',
        parameter: 'temperature'
      }
    };

    render(
      <WeatherChart
        data={emptyData}
        parameter="temperature"
      />
    );

    expect(screen.getByText('No data available for Temperature')).toBeInTheDocument();
    expect(screen.getByText('📊')).toBeInTheDocument();
  });

  test('handles different parameters correctly', () => {
    render(
      <WeatherChart
        data={mockWeatherData}
        parameter="precipitation"
      />
    );

    const chartElement = screen.getByTestId('line-chart');
    const chartData = JSON.parse(chartElement.getAttribute('data-chart-data') || '{}');
    
    expect(chartData.datasets[0].label).toContain('Precipitation');
    expect(chartData.datasets[0].label).toContain('mm');
  });

  test('applies custom className', () => {
    render(
      <WeatherChart
        data={mockWeatherData}
        parameter="temperature"
        className="custom-chart-class"
      />
    );

    const container = screen.getByTestId('line-chart').closest('.custom-chart-class');
    expect(container).toBeInTheDocument();
  });

  test('uses custom height', () => {
    render(
      <WeatherChart
        data={mockWeatherData}
        parameter="temperature"
        height={400}
      />
    );

    const chartContainer = screen.getByTestId('line-chart').parentElement;
    expect(chartContainer).toHaveStyle('height: 400px');
  });
});