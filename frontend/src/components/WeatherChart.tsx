import { Line, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  TimeScale,
} from 'chart.js';
import 'chartjs-adapter-date-fns';
import { WeatherData, TimeSeriesData } from '../types';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  TimeScale
);

interface WeatherChartProps {
  data: WeatherData;
  chartType?: 'line' | 'bar';
  parameter: 'temperature' | 'precipitation' | 'windSpeed' | 'airQuality';
  height?: number;
  className?: string;
}

const WeatherChart: React.FC<WeatherChartProps> = ({
  data,
  chartType = 'line',
  parameter,
  height = 300,
  className = ''
}) => {
  const getParameterConfig = (param: string) => {
    switch (param) {
      case 'temperature':
        return {
          label: 'Temperature',
          unit: '°C',
          color: '#f59e0b',
          backgroundColor: 'rgba(245, 158, 11, 0.1)',
          field: 'temperature'
        };
      case 'precipitation':
        return {
          label: 'Precipitation',
          unit: 'mm',
          color: '#3b82f6',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          field: 'precipitation'
        };
      case 'windSpeed':
        return {
          label: 'Wind Speed',
          unit: 'm/s',
          color: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.1)',
          field: 'windSpeed'
        };
      case 'airQuality':
        return {
          label: 'Air Quality Index',
          unit: 'AQI',
          color: '#a78bfa',
          backgroundColor: 'rgba(167, 139, 250, 0.1)',
          field: 'airQualityIndex'
        };
      default:
        return {
          label: 'Value',
          unit: '',
          color: '#6b7280',
          backgroundColor: 'rgba(107, 114, 128, 0.1)',
          field: 'value'
        };
    }
  };

  const config = getParameterConfig(parameter);
  const timeSeriesData: TimeSeriesData = data[parameter as keyof WeatherData] as TimeSeriesData;

  if (!timeSeriesData || !timeSeriesData.data || timeSeriesData.data.length === 0) {
    return (
      <div className={`bg-surface rounded-2xl shadow-lg border border-border/60 p-8 ${className}`}>
        <div className="text-center">
          <h3 className="text-xl font-bold text-text-primary mb-2">No Data Available</h3>
          <p className="text-text-secondary">No {config.label.toLowerCase()} data available for the selected time period</p>
        </div>
      </div>
    );
  }

  // Prepare chart data
  const chartData = {
    labels: timeSeriesData.data.map(point => point.timestamp),
    datasets: [
      {
        label: `${config.label} (${config.unit})`,
        data: timeSeriesData.data.map(point => {
          const value = point[config.field as keyof typeof point];
          return value !== null && value !== undefined ? value : null;
        }),
        borderColor: config.color,
        backgroundColor: config.backgroundColor,
        borderWidth: 2,
        fill: chartType === 'line',
        tension: 0.4,
        pointRadius: 3,
        pointHoverRadius: 5,
      }
    ]
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top' as const,
      },
      title: {
        display: true,
        text: `${config.label} Over Time`,
        font: {
          size: 16,
          weight: 'bold' as const,
        }
      },
      tooltip: {
        mode: 'index' as const,
        intersect: false,
        callbacks: {
          label: function(context: any) {
            const value = context.parsed.y;
            return `${config.label}: ${value !== null ? value.toFixed(2) : 'N/A'} ${config.unit}`;
          },
          title: function(context: any) {
            const date = new Date(context[0].label);
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
          }
        }
      }
    },
    scales: {
      x: {
        type: 'time' as const,
        time: {
          displayFormats: {
            day: 'MMM dd',
            week: 'MMM dd',
            month: 'MMM yyyy'
          }
        },
        title: {
          display: true,
          text: 'Date'
        }
      },
      y: {
        beginAtZero: parameter === 'precipitation',
        title: {
          display: true,
          text: `${config.label} (${config.unit})`
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      }
    },
    interaction: {
      mode: 'nearest' as const,
      axis: 'x' as const,
      intersect: false
    }
  };

  const ChartComponent = chartType === 'bar' ? Bar : Line;

  return (
    <div className={`bg-surface rounded-2xl shadow-lg border border-border/60 p-6 ${className}`}>
      <div className="relative">
        <div className="flex items-center gap-3 mb-4">
          <div>
            <h3 className="text-lg font-bold text-text-primary">
              {config.label} Analysis
            </h3>
            <p className="text-text-secondary text-sm">Real-time data visualization</p>
          </div>
        </div>
        <div style={{ height: `${height}px` }}>
          <ChartComponent data={chartData} options={options} />
        </div>
      </div>
    </div>
  );
};

export default WeatherChart;
