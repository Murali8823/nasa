import React, { useState, useEffect } from 'react';
import { LatLng, LocationInfo } from '../types';
import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  Area,
  AreaChart
} from 'recharts';

interface ForecastProbabilities {
  [key: string]: number;
}

interface ForecastUncertainty {
  mean_ci_lower: number;
  mean_ci_upper: number;
  std_ci_lower: number;
  std_ci_upper: number;
  confidence_level: number;
}

interface VariableForecast {
  variable: string;
  historical_mean: number;
  adjusted_mean: number;
  std_dev: number;
  trend_slope: number;
  trend_r2: number;
  probabilities: ForecastProbabilities;
  uncertainty: ForecastUncertainty;
  thresholds: number[];
  n_samples: number;
  year_range: [number, number];
  error?: string;
}

interface StatisticalForecastData {
  target_date: string;
  target_year: number;
  window_days: number;
  data_period: {
    start_year: number;
    end_year: number;
    total_records: number;
    window_samples: number;
  };
  variables: {
    [key: string]: VariableForecast;
  };
  location: LocationInfo;
  methodology: {
    type: string;
    description: string;
    data_source: string;
    window_method: string;
    trend_adjustment: string;
    uncertainty_method: string;
    distribution_assumption: string;
  };
}

interface StatisticalForecastProps {
  location: LatLng;
  targetDate: string;
  onClose?: () => void;
}

const StatisticalForecast: React.FC<StatisticalForecastProps> = ({
  location,
  targetDate,
  onClose
}) => {
  const [forecastData, setForecastData] = useState<StatisticalForecastData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedVariable, setSelectedVariable] = useState<string>('T2M');

  const variableNames = {
    T2M: 'Temperature',
    RH2M: 'Humidity',
    PRECTOTCORR: 'Precipitation',
    WS2M: 'Wind Speed'
  };

  const variableUnits = {
    T2M: '°C',
    RH2M: '%',
    PRECTOTCORR: 'mm/day',
    WS2M: 'm/s'
  };

  const variableIcons = {
    T2M: '🌡️',
    RH2M: '💧',
    PRECTOTCORR: '🌧️',
    WS2M: '💨'
  };

  useEffect(() => {
    fetchForecast();
  }, [location, targetDate]);

  const fetchForecast = async () => {
    setLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams({
        lat: location.lat.toString(),
        lon: location.lng.toString(),
        target_date: targetDate,
        variables: 'T2M,RH2M,PRECTOTCORR,WS2M',
        window_days: '7'
      });

      const response = await fetch(`/api/statistical-forecast/forecast?${params}`);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      
      if (data.success) {
        setForecastData(data.forecast);
      } else {
        throw new Error('Forecast generation failed');
      }
    } catch (err: any) {
      console.error('Forecast error:', err);
      setError(err.message || 'Failed to generate statistical forecast');
    } finally {
      setLoading(false);
    }
  };

  const formatProbability = (prob: number): string => {
    return `${(prob * 100).toFixed(1)}%`;
  };

  const formatTrend = (slope: number, variable: string): string => {
    const unit = variableUnits[variable as keyof typeof variableUnits];
    const decadalChange = slope * 10;
    const direction = decadalChange > 0 ? '↗️' : decadalChange < 0 ? '↘️' : '➡️';
    return `${direction} ${Math.abs(decadalChange).toFixed(3)} ${unit}/decade`;
  };

  if (loading) {
    return (
      <div className="cosmic-card p-8">
        <div className="flex items-center justify-center space-x-4">
          <div className="cosmic-spinner"></div>
          <span className="text-slate-300 text-lg">Generating statistical forecast...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="cosmic-card p-6 border-red-500/30">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-red-400">Forecast Error</h3>
          {onClose && (
            <button onClick={onClose} className="text-slate-400 hover:text-white text-xl">
              ✕
            </button>
          )}
        </div>
        <p className="text-slate-300 mb-4">{error}</p>
        <button
          onClick={fetchForecast}
          className="cosmic-button px-6 py-3 rounded-lg font-semibold"
        >
          Retry Forecast
        </button>
      </div>
    );
  }

  if (!forecastData) {
    return null;
  }

  const selectedVarData = forecastData.variables[selectedVariable];

  return (
    <div className="bg-gradient-to-br from-slate-900/98 to-slate-800/98 backdrop-blur-lg border border-slate-600/30 rounded-2xl p-8 max-w-7xl mx-auto shadow-2xl">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold cosmic-gradient-text mb-2">
            📊 Statistical Weather Forecast
          </h1>
          <p className="text-slate-300 text-lg">
            {forecastData.location.name} • {forecastData.target_date}
          </p>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white text-2xl transition-colors"
          >
            ✕
          </button>
        )}
      </div>

      {/* All Variables Overview - Separate Boxes */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
        {Object.keys(forecastData.variables).map((variable) => {
          const varData = forecastData.variables[variable];
          if (!varData || varData.error) return null;

          return (
            <div 
              key={variable}
              className={`bg-gradient-to-br from-slate-900/95 to-slate-800/95 backdrop-blur-sm border rounded-xl p-6 cursor-pointer transition-all duration-300 cosmic-interactive min-h-[320px] flex flex-col shadow-xl ${
                selectedVariable === variable 
                  ? 'ring-2 ring-cyan-400 border-cyan-400/50 shadow-cyan-400/20' 
                  : 'border-slate-600/40 hover:border-purple-400/50 hover:shadow-purple-400/20'
              }`}
              onClick={() => setSelectedVariable(variable)}
            >
              {/* Variable Header */}
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center space-x-3">
                  <span className="text-3xl cosmic-animate-float">
                    {variableIcons[variable as keyof typeof variableIcons]}
                  </span>
                  <div className="flex-1">
                    <h3 className="font-bold text-white text-lg leading-tight">
                      {variableNames[variable as keyof typeof variableNames]}
                    </h3>
                    <p className="text-xs text-slate-400 mt-1">
                      {variableUnits[variable as keyof typeof variableUnits]}
                    </p>
                  </div>
                </div>
                {selectedVariable === variable && (
                  <div className="w-3 h-3 bg-cyan-400 rounded-full cosmic-pulse flex-shrink-0"></div>
                )}
              </div>

              {/* Predicted Value */}
              <div className="mb-4 p-4 bg-gradient-to-br from-slate-900/90 to-slate-800/90 rounded-lg border border-cyan-400/30 shadow-lg">
                <div className="text-cyan-300 text-sm mb-3 font-medium uppercase tracking-wide">
                  Predicted Value
                </div>
                <div className="text-2xl font-bold cosmic-gradient-text mb-2">
                  {varData.adjusted_mean.toFixed(2)}
                </div>
                <div className="text-xs text-slate-300 leading-relaxed">
                  90% CI: {varData.uncertainty.mean_ci_lower.toFixed(2)} - {varData.uncertainty.mean_ci_upper.toFixed(2)}
                </div>
              </div>

              {/* Historical Average */}
              <div className="mb-4 p-4 bg-gradient-to-br from-slate-800/90 to-slate-700/90 rounded-lg border border-purple-400/30 shadow-lg">
                <div className="text-purple-300 text-sm mb-3 font-medium uppercase tracking-wide">
                  Historical Average
                </div>
                <div className="text-lg font-semibold text-slate-100 mb-2">
                  {varData.historical_mean.toFixed(2)}
                </div>
                <div className="text-xs text-slate-300 leading-relaxed">
                  {varData.year_range[0]} - {varData.year_range[1]}
                </div>
              </div>

              {/* Trend */}
              <div className="border-t border-slate-600/30 pt-4 mt-auto">
                <div className="text-slate-400 text-sm mb-3 font-medium uppercase tracking-wide">
                  Long-term Trend
                </div>
                <div className="text-sm font-semibold text-slate-300 mb-2 leading-relaxed">
                  {formatTrend(varData.trend_slope, variable)}
                </div>
                <div className="text-xs text-slate-400">
                  R² = {varData.trend_r2.toFixed(3)}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected Variable Detailed Analysis */}
      {selectedVarData && (
        <div className="space-y-8">
          {/* Variable Title */}
          <div className="text-center">
            <h2 className="text-4xl font-bold cosmic-gradient-text flex items-center justify-center space-x-4 mb-3">
              <span className="text-5xl cosmic-animate-float">
                {variableIcons[selectedVariable as keyof typeof variableIcons]}
              </span>
              <span>{variableNames[selectedVariable as keyof typeof variableNames]} Analysis</span>
            </h2>
            <p className="text-slate-400 text-lg">Detailed statistical forecast and probability analysis</p>
          </div>

          {/* Probability Analysis with Charts */}
          <div className="bg-gradient-to-br from-slate-900/95 to-slate-800/95 backdrop-blur-sm border border-slate-600/40 rounded-xl p-6 shadow-xl">
            <h3 className="text-2xl font-bold text-slate-100 mb-6 flex items-center space-x-2">
              <span>📈</span>
              <span>Probability Analysis</span>
            </h3>
            
            {/* Probability Bar Chart */}
            <div className="mb-8">
              <h4 className="text-lg font-semibold text-slate-300 mb-4">Exceedance Probabilities</h4>
              <div className="h-80 w-full bg-gradient-to-br from-slate-800/90 to-slate-700/90 rounded-lg p-4 border border-slate-600/30">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={selectedVarData.thresholds.map((threshold) => {
                      const probKey = `P_gt_${threshold}`;
                      const probability = selectedVarData.probabilities[probKey];
                      return {
                        threshold: `>${threshold}${variableUnits[selectedVariable as keyof typeof variableUnits]}`,
                        probability: probability ? probability * 100 : 0,
                        probabilityDecimal: probability || 0
                      };
                    })}
                    margin={{ top: 20, right: 30, left: 20, bottom: 60 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis 
                      dataKey="threshold" 
                      stroke="#cbd5e1"
                      fontSize={12}
                      angle={-45}
                      textAnchor="end"
                      height={80}
                    />
                    <YAxis 
                      stroke="#cbd5e1"
                      fontSize={12}
                      label={{ value: 'Probability (%)', angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#cbd5e1' } }}
                    />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: '#1e293b', 
                        border: '1px solid #64ffda',
                        borderRadius: '12px',
                        color: '#f1f5f9',
                        boxShadow: '0 8px 32px rgba(0, 0, 0, 0.3)'
                      }}
                      formatter={(value: any) => [`${value.toFixed(1)}%`, 'Probability']}
                    />
                    <Bar 
                      dataKey="probability" 
                      fill="url(#probabilityGradient)"
                      radius={[6, 6, 0, 0]}
                    />
                    <defs>
                      <linearGradient id="probabilityGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#64ffda" />
                        <stop offset="50%" stopColor="#7c3aed" />
                        <stop offset="100%" stopColor="#06b6d4" />
                      </linearGradient>
                    </defs>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Probability Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {selectedVarData.thresholds.map((threshold) => {
                const probKey = `P_gt_${threshold}`;
                const probability = selectedVarData.probabilities[probKey];
                
                if (probability === undefined) return null;

                return (
                  <div key={threshold} className="bg-gradient-to-br from-slate-800/90 to-slate-700/90 rounded-lg p-4 border border-slate-600/30 shadow-lg">
                    <div className="text-slate-200 text-sm font-medium mb-2">
                      P({variableNames[selectedVariable as keyof typeof variableNames]} &gt; {threshold} {variableUnits[selectedVariable as keyof typeof variableUnits]})
                    </div>
                    <div className="text-2xl font-bold text-slate-100 mb-3">
                      {formatProbability(probability)}
                    </div>
                    <div className="w-full bg-slate-900/60 rounded-full h-3 border border-slate-600/20">
                      <div
                        className="bg-gradient-to-r from-cyan-400 to-purple-500 h-3 rounded-full transition-all duration-700"
                        style={{ width: `${probability * 100}%` }}
                      ></div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Distribution Visualization */}
          <div className="bg-gradient-to-br from-slate-900/95 to-slate-800/95 backdrop-blur-sm border border-slate-600/40 rounded-xl p-6 shadow-xl">
            <h3 className="text-2xl font-bold text-slate-100 mb-6 flex items-center space-x-2">
              <span>📊</span>
              <span>Distribution Analysis</span>
            </h3>
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Normal Distribution Curve */}
              <div className="bg-gradient-to-br from-slate-800/90 to-slate-700/90 rounded-lg p-4 border border-slate-600/30 shadow-lg">
                <h4 className="text-lg font-semibold text-slate-200 mb-4">Predicted Distribution</h4>
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={(() => {
                        const mean = selectedVarData.adjusted_mean;
                        const std = selectedVarData.std_dev;
                        const points = [];
                        for (let i = -3; i <= 3; i += 0.1) {
                          const x = mean + i * std;
                          const y = Math.exp(-0.5 * i * i) / Math.sqrt(2 * Math.PI);
                          points.push({
                            value: x,
                            density: y,
                            label: x.toFixed(1)
                          });
                        }
                        return points;
                      })()}
                      margin={{ top: 20, right: 30, left: 20, bottom: 40 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis 
                        dataKey="value" 
                        stroke="#cbd5e1"
                        fontSize={12}
                        label={{ 
                          value: `${variableNames[selectedVariable as keyof typeof variableNames]} (${variableUnits[selectedVariable as keyof typeof variableUnits]})`, 
                          position: 'insideBottom', 
                          offset: -10, 
                          style: { textAnchor: 'middle', fill: '#cbd5e1' } 
                        }}
                      />
                      <YAxis 
                        stroke="#cbd5e1"
                        fontSize={12}
                        label={{ 
                          value: 'Probability Density', 
                          angle: -90, 
                          position: 'insideLeft', 
                          style: { textAnchor: 'middle', fill: '#cbd5e1' } 
                        }}
                      />
                      <Tooltip 
                        contentStyle={{ 
                          backgroundColor: '#1e293b', 
                          border: '1px solid #64ffda',
                          borderRadius: '12px',
                          color: '#f1f5f9'
                        }}
                        formatter={(value: any, name: string) => [
                          name === 'density' ? value.toFixed(4) : value.toFixed(2),
                          name === 'density' ? 'Density' : 'Value'
                        ]}
                      />
                      <Area 
                        type="monotone" 
                        dataKey="density" 
                        stroke="#64ffda" 
                        fill="url(#distributionGradient)"
                        strokeWidth={3}
                      />
                      <defs>
                        <linearGradient id="distributionGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#64ffda" stopOpacity={0.8} />
                          <stop offset="100%" stopColor="#7c3aed" stopOpacity={0.2} />
                        </linearGradient>
                      </defs>
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Confidence Interval Visualization */}
              <div className="bg-gradient-to-br from-slate-800/90 to-slate-700/90 rounded-lg p-4 border border-slate-600/30 shadow-lg">
                <h4 className="text-lg font-semibold text-slate-200 mb-4">Confidence Intervals</h4>
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={[
                        {
                          metric: 'Predicted Value',
                          value: selectedVarData.adjusted_mean,
                          lower: selectedVarData.uncertainty.mean_ci_lower,
                          upper: selectedVarData.uncertainty.mean_ci_upper
                        },
                        {
                          metric: 'Historical Average',
                          value: selectedVarData.historical_mean,
                          lower: selectedVarData.historical_mean - selectedVarData.std_dev,
                          upper: selectedVarData.historical_mean + selectedVarData.std_dev
                        }
                      ]}
                      margin={{ top: 20, right: 30, left: 20, bottom: 40 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis 
                        dataKey="metric" 
                        stroke="#cbd5e1"
                        fontSize={12}
                      />
                      <YAxis 
                        stroke="#cbd5e1"
                        fontSize={12}
                        label={{ 
                          value: `${variableNames[selectedVariable as keyof typeof variableNames]} (${variableUnits[selectedVariable as keyof typeof variableUnits]})`, 
                          angle: -90, 
                          position: 'insideLeft', 
                          style: { textAnchor: 'middle', fill: '#cbd5e1' } 
                        }}
                      />
                      <Tooltip 
                        contentStyle={{ 
                          backgroundColor: '#1e293b', 
                          border: '1px solid #64ffda',
                          borderRadius: '12px',
                          color: '#f1f5f9'
                        }}
                        formatter={(value: any) => [value.toFixed(2), 'Value']}
                      />
                      <Bar 
                        dataKey="value" 
                        fill="url(#confidenceGradient)"
                        radius={[6, 6, 0, 0]}
                      />
                      <defs>
                        <linearGradient id="confidenceGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#10b981" />
                          <stop offset="100%" stopColor="#06b6d4" />
                        </linearGradient>
                      </defs>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>

          {/* Information Boxes - Separate and Clear */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Data Quality Box */}
            <div className="bg-gradient-to-br from-slate-900/95 to-slate-800/95 backdrop-blur-sm border border-emerald-400/40 rounded-xl p-6 min-h-[280px] flex flex-col shadow-xl shadow-emerald-400/10">
              <div className="flex items-center space-x-3 mb-6">
                <span className="text-3xl cosmic-animate-float">📋</span>
                <h3 className="text-2xl font-bold text-emerald-300">Data Quality</h3>
              </div>
              <div className="space-y-4 flex-1">
                <div className="flex justify-between items-center py-3 border-b border-emerald-300/20">
                  <span className="text-slate-300 font-semibold text-sm uppercase tracking-wide">
                    Sample Size:
                  </span>
                  <span className="text-emerald-300 font-bold text-lg">
                    {selectedVarData.n_samples} days
                  </span>
                </div>
                <div className="flex justify-between items-center py-3 border-b border-emerald-300/20">
                  <span className="text-slate-300 font-semibold text-sm uppercase tracking-wide">
                    Data Period:
                  </span>
                  <span className="text-slate-100 font-bold text-right">
                    {forecastData.data_period.start_year} - {forecastData.data_period.end_year}
                  </span>
                </div>
                <div className="flex justify-between items-center py-3 border-b border-emerald-300/20">
                  <span className="text-slate-300 font-semibold text-sm uppercase tracking-wide">
                    Window:
                  </span>
                  <span className="text-slate-100 font-bold">
                    ±{forecastData.window_days} days
                  </span>
                </div>
                <div className="flex justify-between items-center py-3">
                  <span className="text-slate-300 font-semibold text-sm uppercase tracking-wide">
                    Total Records:
                  </span>
                  <span className="text-emerald-300 font-bold text-lg">
                    {forecastData.data_period.total_records.toLocaleString()}
                  </span>
                </div>
              </div>
            </div>

            {/* Methodology Box */}
            <div className="bg-gradient-to-br from-slate-900/95 to-slate-800/95 backdrop-blur-sm border border-blue-400/40 rounded-xl p-6 min-h-[280px] flex flex-col shadow-xl shadow-blue-400/10">
              <div className="flex items-center space-x-3 mb-6">
                <span className="text-3xl cosmic-animate-float">🔬</span>
                <h3 className="text-2xl font-bold text-blue-300">Methodology</h3>
              </div>
              <div className="space-y-4 flex-1">
                <div className="py-3 border-b border-blue-300/20">
                  <div className="text-slate-300 text-sm font-semibold mb-2 uppercase tracking-wide">
                    Analysis Type:
                  </div>
                  <div className="text-slate-100 font-bold break-words">
                    {forecastData.methodology.type}
                  </div>
                </div>
                <div className="py-3 border-b border-blue-300/20">
                  <div className="text-slate-300 text-sm font-semibold mb-2 uppercase tracking-wide">
                    Distribution:
                  </div>
                  <div className="text-slate-100 font-bold break-words">
                    {forecastData.methodology.distribution_assumption}
                  </div>
                </div>
                <div className="py-3 border-b border-blue-300/20">
                  <div className="text-slate-300 text-sm font-semibold mb-2 uppercase tracking-wide">
                    Trend Adjustment:
                  </div>
                  <div className="text-slate-100 font-bold break-words">
                    {forecastData.methodology.trend_adjustment}
                  </div>
                </div>
                <div className="py-3">
                  <div className="text-slate-300 text-sm font-semibold mb-2 uppercase tracking-wide">
                    Uncertainty Method:
                  </div>
                  <div className="text-slate-100 font-bold break-words">
                    {forecastData.methodology.uncertainty_method}
                  </div>
                </div>
              </div>
            </div>

            {/* Interpretation Box */}
            <div className="bg-gradient-to-br from-purple-900/90 to-indigo-900/90 backdrop-blur-sm border border-purple-400/50 rounded-xl p-6 min-h-[280px] flex flex-col shadow-xl shadow-purple-400/20">
              <div className="flex items-center space-x-3 mb-6">
                <span className="text-3xl cosmic-animate-float">💡</span>
                <h3 className="text-2xl font-bold text-purple-200">Interpretation</h3>
              </div>
              <div className="space-y-4 flex-1">
                <div className="bg-gradient-to-br from-slate-800/90 to-slate-700/90 p-4 rounded-lg border border-purple-300/30 shadow-lg">
                  <div className="text-slate-200 leading-relaxed text-sm mb-4">
                    Based on <span className="text-cyan-300 font-bold">{selectedVarData.n_samples}</span> historical observations from similar dates, 
                    the predicted {variableNames[selectedVariable as keyof typeof variableNames].toLowerCase()} 
                    for <span className="text-purple-300 font-bold">{forecastData.target_date}</span> is:
                  </div>
                  <div className="text-center p-4 bg-gradient-to-br from-slate-900/80 to-slate-800/80 rounded-lg border border-cyan-300/30">
                    <div className="text-3xl font-bold cosmic-gradient-text mb-2">
                      {selectedVarData.adjusted_mean.toFixed(2)} {variableUnits[selectedVariable as keyof typeof variableUnits]}
                    </div>
                    <div className="text-sm text-slate-300 leading-relaxed">
                      90% confidence interval:<br />
                      {selectedVarData.uncertainty.mean_ci_lower.toFixed(2)} - {selectedVarData.uncertainty.mean_ci_upper.toFixed(2)}
                    </div>
                  </div>
                </div>
                
                {Math.abs(selectedVarData.trend_slope) > 0.001 && (
                  <div className="bg-gradient-to-br from-slate-800/90 to-slate-700/90 p-4 rounded-lg border border-purple-300/30 shadow-lg">
                    <div className="text-slate-200 leading-relaxed text-sm">
                      The long-term trend shows a <span className={`font-bold ${selectedVarData.trend_slope > 0 ? 'text-red-300' : 'text-green-300'}`}>
                        {selectedVarData.trend_slope > 0 ? 'increasing' : 'decreasing'}
                      </span> pattern of <span className="text-yellow-300 font-bold">
                        {Math.abs(selectedVarData.trend_slope * 10).toFixed(3)} {variableUnits[selectedVariable as keyof typeof variableUnits]}/decade
                      </span>.
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default StatisticalForecast;