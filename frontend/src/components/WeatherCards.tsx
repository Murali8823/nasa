import { WeatherData, LocationInfo, DateRange } from '../types';

interface WeatherCardProps {
  title: string;
  value: string | number;
  unit: string;
  icon: string;
  trend?: 'up' | 'down' | 'stable';
  className?: string;
}

const WeatherCard: React.FC<WeatherCardProps> = ({
  title,
  value,
  unit,
  icon,
  trend,
  className = ''
}) => {
  const getTrendIcon = () => {
    switch (trend) {
      case 'up':
        return '↗️';
      case 'down':
        return '↘️';
      case 'stable':
        return '→';
      default:
        return '';
    }
  };

  const getTrendColor = () => {
    switch (trend) {
      case 'up':
        return 'text-red-500';
      case 'down':
        return 'text-primary';
      case 'stable':
        return 'text-text-secondary';
      default:
        return '';
    }
  };

  return (
    <div className={`group relative bg-surface rounded-2xl shadow-lg border border-border/60 p-6 transition-all duration-300 hover:scale-105 ${className}`}>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-text-secondary">{title}</h3>
        <div className="p-2 bg-background rounded-xl group-hover:scale-110 transition-transform duration-300">
          <span className="text-2xl">{icon}</span>
        </div>
      </div>
      <div className="flex items-baseline mb-2">
        <span className="text-3xl font-bold text-text-primary">
          {typeof value === 'number' ? value.toFixed(1) : value}
        </span>
        <span className="ml-2 text-sm font-medium text-text-secondary">{unit}</span>
        {trend && (
          <span className={`ml-3 text-lg ${getTrendColor()}`}>
            {getTrendIcon()}
          </span>
        )}
      </div>
    </div>
  );
};

interface WeatherCardsProps {
  data: WeatherData;
  location: LocationInfo;
  dateRange: DateRange;
  loading?: boolean;
  error?: string;
}

const WeatherCards: React.FC<WeatherCardsProps> = ({
  data,
  location,
  dateRange,
  loading = false,
  error
}) => {
  if (loading) {
    return (
      <div className="grid grid-cols-4 gap-4">
        {[...Array(4)].map((_, index) => (
          <div key={index} className="bg-surface rounded-lg shadow-md p-6 animate-pulse">
            <div className="h-4 bg-gray-100 rounded mb-2"></div>
            <div className="h-8 bg-gray-100 rounded"></div>
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <div className="flex items-center">
          <span className="text-red-500 mr-2">⚠️</span>
          <span className="text-red-700">{error}</span>
        </div>
      </div>
    );
  }

  // Calculate current/latest values from time series data
  const getLatestValue = (timeSeries: any) => {
    if (!timeSeries?.data || timeSeries.data.length === 0) return null;
    return timeSeries.data[timeSeries.data.length - 1];
  };

  const getAverageValue = (timeSeries: any, field: string) => {
    if (!timeSeries?.data || timeSeries.data.length === 0) return 0;
    const values = timeSeries.data
      .map((point: any) => point[field])
      .filter((val: any) => val !== null && val !== undefined);
    return values.length > 0 ? values.reduce((a: number, b: number) => a + b, 0) / values.length : 0;
  };

  const temperatureData = getLatestValue(data.temperature);
  const precipitationData = getLatestValue(data.precipitation);
  const windData = getLatestValue(data.windSpeed);
  const airQualityData = getLatestValue(data.airQuality);

  const avgTemp = getAverageValue(data.temperature, 'temperature');
  const avgPrecip = getAverageValue(data.precipitation, 'precipitation');
  const avgWind = getAverageValue(data.windSpeed, 'windSpeed');
  const avgAqi = getAverageValue(data.airQuality, 'airQualityIndex');

  return (
    <div className="space-y-8">
      {/* Enhanced Location Info */}
      <div className="relative overflow-hidden bg-surface rounded-2xl p-8 shadow-lg border border-border/60">
        <div className="relative z-10">
          <div className="flex items-center gap-4 mb-6">
            <div>
              <h2 className="text-2xl font-bold text-text-primary">
                Weather Command Center
              </h2>
              <p className="text-text-secondary">Real-time climate analysis and insights</p>
            </div>
          </div>
          
          <div className="grid grid-cols-2 gap-6">
            <div className="bg-background rounded-xl p-6 border border-border">
              <div className="flex items-center gap-3 mb-3">
                <span className="text-xl">📍</span>
                <span className="font-semibold text-text-primary">Mission Location</span>
              </div>
              <p className="text-text-secondary font-medium">
                {location.name || `${location.latitude.toFixed(4)}, ${location.longitude.toFixed(4)}`}
              </p>
            </div>
            
            <div className="bg-background rounded-xl p-6 border border-border">
              <div className="flex items-center gap-3 mb-3">
                <span className="text-xl">📅</span>
                <span className="font-semibold text-text-primary">Analysis Period</span>
              </div>
              <p className="text-text-secondary font-medium">
                {dateRange.startDate.toLocaleDateString()} - {dateRange.endDate.toLocaleDateString()}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Enhanced Weather Cards Grid */}
      <div className="grid grid-cols-4 gap-6">
        <WeatherCard
          title="Temperature"
          value={temperatureData?.temperature ?? avgTemp}
          unit="°C"
          icon="🌡️"
          trend={temperatureData?.temperature > avgTemp ? 'up' : temperatureData?.temperature < avgTemp ? 'down' : 'stable'}
        />
        
        <WeatherCard
          title="Precipitation"
          value={precipitationData?.precipitation ?? avgPrecip}
          unit="mm"
          icon="🌧️"
          trend={precipitationData?.precipitation > avgPrecip ? 'up' : precipitationData?.precipitation < avgPrecip ? 'down' : 'stable'}
        />
        
        <WeatherCard
          title="Wind Speed"
          value={windData?.windSpeed ?? avgWind}
          unit="m/s"
          icon="💨"
          trend={windData?.windSpeed > avgWind ? 'up' : windData?.windSpeed < avgWind ? 'down' : 'stable'}
        />
        
        <WeatherCard
          title="Air Quality"
          value={airQualityData?.airQualityIndex ?? avgAqi}
          unit="AQI"
          icon="🌫️"
          trend={airQualityData?.airQualityIndex > avgAqi ? 'up' : airQualityData?.airQualityIndex < avgAqi ? 'down' : 'stable'}
        />
      </div>

      {/* Enhanced Probability Metrics */}
      <div className="relative overflow-hidden bg-surface rounded-2xl p-8 shadow-lg border border-border/60">
        <div className="relative z-10">
          <div className="flex items-center gap-4 mb-8">
            <div>
              <h3 className="text-2xl font-bold text-text-primary">
                Risk Assessment Center
              </h3>
              <p className="text-text-secondary">Advanced probability analysis for extreme weather events</p>
            </div>
          </div>
          
          <div className="grid grid-cols-4 gap-6">
            <div className="group relative bg-background rounded-xl p-6 border border-border hover:border-primary transition-all duration-300">
              <div className="relative z-10 text-center">
                <div className="mb-3">
                  <span className="text-3xl">🌡️</span>
                </div>
                <div className="text-3xl font-bold text-primary mb-2">
                  {(data.probabilities.highTemperatureProb * 100).toFixed(1)}%
                </div>
                <div className="text-sm font-semibold text-text-primary mb-1">High Temperature Risk</div>
                <div className="text-xs text-text-secondary bg-gray-100 rounded-full px-2 py-1 inline-block">&gt;32°C</div>
              </div>
            </div>
            
            <div className="group relative bg-background rounded-xl p-6 border border-border hover:border-primary transition-all duration-300">
              <div className="relative z-10 text-center">
                <div className="mb-3">
                  <span className="text-3xl">🌧️</span>
                </div>
                <div className="text-3xl font-bold text-primary mb-2">
                  {(data.probabilities.heavyRainProb * 100).toFixed(1)}%
                </div>
                <div className="text-sm font-semibold text-text-primary mb-1">Heavy Rain Risk</div>
                <div className="text-xs text-text-secondary bg-gray-100 rounded-full px-2 py-1 inline-block">&gt;50mm/day</div>
              </div>
            </div>
            
            <div className="group relative bg-background rounded-xl p-6 border border-border hover:border-primary transition-all duration-300">
              <div className="relative z-10 text-center">
                <div className="mb-3">
                  <span className="text-3xl">🌫️</span>
                </div>
                <div className="text-3xl font-bold text-primary mb-2">
                  {(data.probabilities.poorAirQualityProb * 100).toFixed(1)}%
                </div>
                <div className="text-sm font-semibold text-text-primary mb-1">Poor Air Quality</div>
                <div className="text-xs text-text-secondary bg-gray-100 rounded-full px-2 py-1 inline-block">AQI &gt;100</div>
              </div>
            </div>
            
            <div className="group relative bg-background rounded-xl p-6 border border-border hover:border-primary transition-all duration-300">
              <div className="relative z-10 text-center">
                <div className="mb-3">
                  <span className="text-3xl">💨</span>
                </div>
                <div className="text-3xl font-bold text-primary mb-2">
                  {(data.probabilities.highWindProb * 100).toFixed(1)}%
                </div>
                <div className="text-sm font-semibold text-text-primary mb-1">High Wind Risk</div>
                <div className="text-xs text-text-secondary bg-gray-100 rounded-full px-2 py-1 inline-block">&gt;25mph</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WeatherCards;