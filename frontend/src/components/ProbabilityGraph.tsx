import { Doughnut, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  ArcElement,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { ProbabilityMetrics } from '../types';

// Register Chart.js components
ChartJS.register(
  ArcElement,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

interface ProbabilityGraphProps {
  probabilities: ProbabilityMetrics;
  parameter?: string;
  threshold?: number;
  className?: string;
  chartType?: 'doughnut' | 'bar';
}

const ProbabilityGraph: React.FC<ProbabilityGraphProps> = ({
  probabilities,
  parameter,
  threshold: _threshold,
  className = '',
  chartType = 'doughnut'
}) => {
  const probabilityData = [
    {
      label: 'High Temperature',
      value: probabilities.highTemperatureProb,
      color: 'rgb(239, 68, 68)',
      backgroundColor: 'rgba(239, 68, 68, 0.8)',
      threshold: '>32°C',
      icon: '🌡️'
    },
    {
      label: 'Heavy Rain',
      value: probabilities.heavyRainProb,
      color: 'rgb(59, 130, 246)',
      backgroundColor: 'rgba(59, 130, 246, 0.8)',
      threshold: '>50mm/day',
      icon: '🌧️'
    },
    {
      label: 'Poor Air Quality',
      value: probabilities.poorAirQualityProb,
      color: 'rgb(168, 85, 247)',
      backgroundColor: 'rgba(168, 85, 247, 0.8)',
      threshold: 'AQI >100',
      icon: '🌫️'
    },
    {
      label: 'High Wind',
      value: probabilities.highWindProb,
      color: 'rgb(34, 197, 94)',
      backgroundColor: 'rgba(34, 197, 94, 0.8)',
      threshold: '>25mph',
      icon: '💨'
    }
  ];

  const getRiskLevel = (probability: number) => {
    if (probability >= 0.7) return { level: 'High', color: 'text-red-600', bgColor: 'bg-red-100' };
    if (probability >= 0.4) return { level: 'Medium', color: 'text-yellow-600', bgColor: 'bg-yellow-100' };
    return { level: 'Low', color: 'text-green-600', bgColor: 'bg-green-100' };
  };

  if (chartType === 'doughnut') {
    // Show individual probability as doughnut chart
    const selectedData = parameter 
      ? probabilityData.find(item => item.label.toLowerCase().includes(parameter.toLowerCase()))
      : probabilityData[0];

    if (!selectedData) return null;

    const chartData = {
      labels: ['Probability', 'Remaining'],
      datasets: [
        {
          data: [selectedData.value * 100, (1 - selectedData.value) * 100],
          backgroundColor: [selectedData.backgroundColor, 'rgba(229, 231, 235, 0.3)'],
          borderColor: [selectedData.color, 'rgba(229, 231, 235, 0.5)'],
          borderWidth: 2,
        }
      ]
    };

    const options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        },
        tooltip: {
          callbacks: {
            label: function(context: any) {
              const label = context.label;
              const value = context.parsed;
              return `${label}: ${value.toFixed(1)}%`;
            }
          }
        }
      },
      cutout: '60%'
    };

    const risk = getRiskLevel(selectedData.value);

    return (
      <div className={`bg-white rounded-lg shadow-md p-6 ${className}`}>
        <div className="text-center mb-4">
          <div className="text-2xl mb-2">{selectedData.icon}</div>
          <h3 className="text-lg font-semibold text-gray-800">{selectedData.label}</h3>
          <p className="text-sm text-gray-600">{selectedData.threshold}</p>
        </div>
        
        <div className="relative" style={{ height: '200px' }}>
          <Doughnut data={chartData} options={options} />
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-800">
                {(selectedData.value * 100).toFixed(1)}%
              </div>
              <div className={`text-sm font-medium ${risk.color}`}>
                {risk.level} Risk
              </div>
            </div>
          </div>
        </div>
        
        <div className={`mt-4 p-3 rounded-md ${risk.bgColor}`}>
          <div className={`text-sm font-medium ${risk.color}`}>
            Risk Assessment: {risk.level}
          </div>
          <div className="text-xs text-gray-600 mt-1">
            Based on historical data and current conditions
          </div>
        </div>
      </div>
    );
  }

  // Bar chart showing all probabilities
  const chartData = {
    labels: probabilityData.map(item => item.label),
    datasets: [
      {
        label: 'Probability (%)',
        data: probabilityData.map(item => item.value * 100),
        backgroundColor: probabilityData.map(item => item.backgroundColor),
        borderColor: probabilityData.map(item => item.color),
        borderWidth: 2,
      }
    ]
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: false
      },
      title: {
        display: true,
        text: 'Extreme Weather Risk Probabilities',
        font: {
          size: 16,
          weight: 'bold' as const,
        }
      },
      tooltip: {
        callbacks: {
          label: function(context: any) {
            return `Probability: ${context.parsed.y.toFixed(1)}%`;
          }
        }
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        title: {
          display: true,
          text: 'Probability (%)'
        },
        ticks: {
          callback: function(value: any) {
            return value + '%';
          }
        }
      },
      x: {
        title: {
          display: true,
          text: 'Risk Categories'
        }
      }
    }
  };

  return (
    <div className={`bg-white rounded-lg shadow-md p-6 ${className}`}>
      <div style={{ height: '300px' }}>
        <Bar data={chartData} options={options} />
      </div>
      
      <div className="mt-4 grid grid-cols-2 gap-2">
        {probabilityData.map((item, index) => {
          const risk = getRiskLevel(item.value);
          return (
            <div key={index} className="flex items-center justify-between p-2 bg-gray-50 rounded">
              <div className="flex items-center">
                <span className="mr-2">{item.icon}</span>
                <div>
                  <div className="text-sm font-medium">{item.label}</div>
                  <div className="text-xs text-gray-500">{item.threshold}</div>
                </div>
              </div>
              <div className="text-right">
                <div className="text-sm font-bold">{(item.value * 100).toFixed(1)}%</div>
                <div className={`text-xs ${risk.color}`}>{risk.level}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ProbabilityGraph;