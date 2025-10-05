import { useState } from 'react';
import WeatherCards from './WeatherCards';
import WeatherChart from './WeatherChart';
import ProbabilityGraph from './ProbabilityGraph';
import DataExportButton from './DataExportButton';
import BatchExportModal from './BatchExportModal';
import { WeatherDashboardProps } from '../types';

const WeatherDashboard: React.FC<WeatherDashboardProps> = ({
  data,
  location,
  dateRange,
  loading = false,
  error
}) => {
  const [selectedParameter, setSelectedParameter] = useState<'temperature' | 'precipitation' | 'windSpeed' | 'airQuality'>('temperature');
  const [chartType, setChartType] = useState<'line' | 'bar'>('line');
  const [showBatchExport, setShowBatchExport] = useState(false);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="bg-surface rounded-lg shadow-md p-6 animate-pulse">
          <div className="h-6 bg-gray-100 rounded mb-4"></div>
          <div className="grid grid-cols-4 gap-4">
            {[...Array(4)].map((_, index) => (
              <div key={index} className="h-24 bg-gray-100 rounded"></div>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-2 gap-6">
          <div className="bg-surface rounded-lg shadow-md p-6 animate-pulse">
            <div className="h-64 bg-gray-100 rounded"></div>
          </div>
          <div className="bg-surface rounded-lg shadow-md p-6 animate-pulse">
            <div className="h-64 bg-gray-100 rounded"></div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6">
        <div className="flex items-center mb-4">
          <span className="text-red-500 text-2xl mr-3">⚠️</span>
          <h3 className="text-lg font-semibold text-red-800">Error Loading Weather Data</h3>
        </div>
        <p className="text-red-700 mb-4">{error}</p>
        <button 
          onClick={() => window.location.reload()}
          className="px-4 py-2 bg-primary text-white rounded-md hover:bg-primary/90 transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  const parameterOptions = [
    { value: 'temperature', label: 'Temperature', icon: '🌡️' },
    { value: 'precipitation', label: 'Precipitation', icon: '🌧️' },
    { value: 'windSpeed', label: 'Wind Speed', icon: '💨' },
    { value: 'airQuality', label: 'Air Quality', icon: '🌫️' }
  ];

  return (
    <div className="space-y-6">
      {/* Weather Summary Cards */}
      <WeatherCards
        data={data}
        location={location}
        dateRange={dateRange}
        loading={loading}
        error={error}
      />

      {/* Chart Controls and Export Actions */}
      <div className="bg-surface rounded-lg shadow-md p-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            <h3 className="text-lg font-semibold text-text-primary">Data Visualization</h3>
            <div className="flex items-center space-x-2">
              <label className="text-sm font-medium text-text-secondary">Parameter:</label>
              <select
                value={selectedParameter}
                onChange={(e) => setSelectedParameter(e.target.value as any)}
                className="px-3 py-1 border border-border rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-primary bg-background"
              >
                {parameterOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.icon} {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            {/* Chart Type Controls */}
            <div className="flex items-center space-x-2">
              <label className="text-sm font-medium text-text-secondary">Chart Type:</label>
              <div className="flex bg-background rounded-md p-1">
                <button
                  onClick={() => setChartType('line')}
                  className={`px-3 py-1 text-sm rounded transition-colors ${
                    chartType === 'line'
                      ? 'bg-primary text-white'
                      : 'text-text-secondary hover:text-text-primary'
                  }`}
                >
                  📈 Line
                </button>
                <button
                  onClick={() => setChartType('bar')}
                  className={`px-3 py-1 text-sm rounded transition-colors ${
                    chartType === 'bar'
                      ? 'bg-primary text-white'
                      : 'text-text-secondary hover:text-text-primary'
                  }`}
                >
                  📊 Bar
                </button>
              </div>
            </div>

            {/* Export Actions */}
            <div className="flex items-center space-x-2">
              <DataExportButton
                selectedLocation={{
                  lat: location.latitude,
                  lng: location.longitude
                }}
                dateRange={{
                  start: dateRange.startDate.toISOString().split('T')[0],
                  end: dateRange.endDate.toISOString().split('T')[0]
                }}
                className="text-sm"
              />
              
              <button
                  onClick={() => setShowBatchExport(true)}
                  className="inline-flex items-center px-3 py-2 bg-secondary text-white rounded-md hover:bg-secondary/90 focus:outline-none focus:ring-2 focus:ring-secondary transition-colors text-sm"
                >
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                  </svg>
                  Batch Export
                </button>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-2 gap-6">
        {/* Time Series Chart */}
        <WeatherChart
          data={data}
          chartType={chartType}
          parameter={selectedParameter}
          height={350}
          className="col-span-2"
        />
      </div>

      {/* Probability Analysis */}
      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2">
          <ProbabilityGraph
            probabilities={data.probabilities}
            chartType="bar"
            className="h-full"
          />
        </div>
        
        <div className="space-y-4">
          <ProbabilityGraph
            probabilities={data.probabilities}
            parameter="temperature"
            chartType="doughnut"
          />
        </div>
      </div>

      {/* Additional Insights */}
      <div className="bg-surface rounded-lg p-6">
        <h3 className="text-lg font-semibold text-text-primary mb-4">📊 Data Insights</h3>
        <div className="grid grid-cols-2 gap-4">
          <div className="bg-background rounded-lg p-4">
            <h4 className="font-medium text-text-secondary mb-2">Data Quality</h4>
            <div className="text-sm text-text-secondary">
              <p>• Temperature data: {data.temperature?.data?.length || 0} points</p>
              <p>• Precipitation data: {data.precipitation?.data?.length || 0} points</p>
              <p>• Wind data: {data.windSpeed?.data?.length || 0} points</p>
              <p>• Air quality data: {data.airQuality?.data?.length || 0} points</p>
            </div>
          </div>
          
          <div className="bg-background rounded-lg p-4">
            <h4 className="font-medium text-text-secondary mb-2">Risk Summary</h4>
            <div className="text-sm text-text-secondary">
              <p>• Highest risk: {
                Object.entries(data.probabilities)
                  .reduce((max, [key, value]) => value > max.value ? { key, value } : max, { key: '', value: 0 })
                  .key.replace(/([A-Z])/g, ' $1').toLowerCase()
              }</p>
              <p>• Data period: {Math.ceil((dateRange.endDate.getTime() - dateRange.startDate.getTime()) / (1000 * 60 * 60 * 24))} days</p>
              <p>• Location: {location.name || 'Custom coordinates'}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Batch Export Modal */}
      <BatchExportModal
        isOpen={showBatchExport}
        onClose={() => setShowBatchExport(false)}
        savedLocations={[]} // TODO: Load from user profile service
      />
    </div>
  );
};

export default WeatherDashboard;