import { useState, useCallback, useEffect } from 'react';
import {
  MapPicker,
  WeatherDashboard,
  GeminiChatWidget,
  DataExportButton,
  ErrorBoundary,
  LoadingOverlay,
  ErrorNotification,
  SuccessNotification,
  StatisticalForecast,
  LocationSearch,
  AreaSelector
} from './components';
import { LatLng, WeatherData, DateRange, ChatMessage, LocationInfo, ErrorResponse } from './types';
import { useErrorHandler } from './hooks/useErrorHandler';
import { useNotifications } from './hooks/useNotifications';
import './styles/animations.css';
import './styles/responsive.css';
import './styles/cosmic-theme.css';

function App() {
  const [selectedLocation, setSelectedLocation] = useState<LatLng | null>(null);
  const [, setSelectedRegion] = useState<LatLng[] | null>(null);
  const [locationInfo, setLocationInfo] = useState<LocationInfo | null>(null);
  const [currentView, setCurrentView] = useState<'map' | 'dashboard' | 'forecast'>('map');
  const [isLoading, setIsLoading] = useState(false);
  const [weatherData, setWeatherData] = useState<WeatherData | null>(null);
  const [dateRange, setDateRange] = useState<DateRange>({
    startDate: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000),
    endDate: new Date()
  });
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [isChatLoading, setIsChatLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState('Loading...');
  const [backendConnected, setBackendConnected] = useState<boolean | null>(null);
  const [selectedArea, setSelectedArea] = useState<[number, number, number, number] | null>(null);
  const [selectedPolygon, setSelectedPolygon] = useState<LatLng[] | null>(null);
  const [areaName, setAreaName] = useState<string>('');

  // Enhanced error handling and notifications
  const {
    errors,
    addError,
    clearError,
    clearAllErrors,
    retryOperation
  } = useErrorHandler();

  const {
    successMessages,
    addSuccessMessage,
    dismissSuccessMessage
  } = useNotifications();

  // Check backend connection status
  const checkBackendConnection = useCallback(async () => {
    try {
      const response = await fetch('/health', { 
        method: 'GET',
        signal: AbortSignal.timeout(5000) // 5 second timeout
      });
      setBackendConnected(response.ok);
      return response.ok;
    } catch (error) {
      setBackendConnected(false);
      return false;
    }
  }, []);

  // Check connection on mount
  useEffect(() => {
    checkBackendConnection();
    // Check every 30 seconds
    const interval = setInterval(checkBackendConnection, 30000);
    return () => clearInterval(interval);
  }, [checkBackendConnection]);

  const handleLocationSelect = useCallback(async (coordinates: LatLng) => {
    setSelectedLocation(coordinates);
    clearAllErrors();

    const location: LocationInfo = {
      latitude: coordinates.lat,
      longitude: coordinates.lng,
      name: `Location ${coordinates.lat.toFixed(4)}, ${coordinates.lng.toFixed(4)}`
    };
    setLocationInfo(location);

    addSuccessMessage(
      'Location selected successfully!',
      `Coordinates: ${coordinates.lat.toFixed(4)}, ${coordinates.lng.toFixed(4)}`,
      { duration: 3000 }
    );
  }, [clearAllErrors, addSuccessMessage]);

  const handleRegionSelect = useCallback((polygon: LatLng[]) => {
    setSelectedRegion(polygon);
  }, []);

  const fetchWeatherData = useCallback(async (location: LatLng, dateRange: DateRange) => {
    const operationId = `fetch_weather_${location.lat}_${location.lng}`;

    setIsLoading(true);
    setLoadingMessage('Fetching weather data from NASA satellites...');
    clearAllErrors();

    try {
      await retryOperation(async () => {
        const params = new URLSearchParams({
          lat: location.lat.toString(),
          lon: location.lng.toString(),
          start_date: dateRange.startDate.toISOString().split('T')[0],
          end_date: dateRange.endDate.toISOString().split('T')[0],
          parameters: 'temperature,precipitation,wind_speed,air_quality'
        });

        // First try to check if backend is available
        const healthResponse = await fetch('/health');
        if (!healthResponse.ok) {
          setBackendConnected(false);
          throw new Error('Backend service unavailable');
        }
        setBackendConnected(true);

        const response = await fetch(`/api/weather-data?${params}`, {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });

        if (!response.ok) {
          if (response.status === 404) {
            throw new Error('Weather data endpoint not found');
          } else if (response.status >= 500) {
            throw new Error('Server error occurred');
          } else {
            const errorData: ErrorResponse = await response.json().catch(() => ({ message: 'Unknown error' }));
            throw new Error(errorData.message || 'Failed to fetch weather data');
          }
        }

        const data = await response.json();
        setWeatherData(data.weatherData || data);
        setCurrentView('dashboard');

        addSuccessMessage(
          'Weather data loaded successfully!',
          `Data retrieved for ${Math.ceil((dateRange.endDate.getTime() - dateRange.startDate.getTime()) / (1000 * 60 * 60 * 24))} days`,
          { duration: 4000 }
        );
      }, operationId);

    } catch (error: any) {
      console.error('Error fetching weather data:', error);
      setBackendConnected(false);
      
      // Provide more specific error messages
      let errorMessage = 'Failed to fetch weather data from NASA APIs';
      if (error.message.includes('Backend service unavailable')) {
        errorMessage = 'Backend service is not running. Please start the backend server.';
      } else if (error.message.includes('ECONNREFUSED')) {
        errorMessage = 'Cannot connect to backend. Please ensure the backend is running on port 8000.';
      }
      
      addError(error, errorMessage);

      // Fall back to mock data for demo
      setWeatherData(mockWeatherData);
      setCurrentView('dashboard');

      addSuccessMessage(
        'Demo data loaded',
        'Using sample data for demonstration purposes. Start the backend for live data.',
        { duration: 5000 }
      );
    } finally {
      setIsLoading(false);
    }
  }, [retryOperation, clearAllErrors, addError, addSuccessMessage]);

  const handleDateRangeChange = useCallback((newDateRange: DateRange) => {
    setDateRange(newDateRange);
    if (selectedLocation && currentView === 'dashboard') {
      fetchWeatherData(selectedLocation, newDateRange);
    }
  }, [selectedLocation, currentView, fetchWeatherData]);

  const showWeatherDashboard = useCallback(() => {
    if (selectedLocation) {
      fetchWeatherData(selectedLocation, dateRange);
    } else {
      setWeatherData(mockWeatherData);
      setLocationInfo({
        latitude: 40.7128,
        longitude: -74.0060,
        name: 'Demo Location (New York City)'
      });
      setCurrentView('dashboard');
    }
  }, [selectedLocation, dateRange, fetchWeatherData]);

  const backToMap = useCallback(() => {
    setCurrentView('map');
    clearAllErrors();
  }, [clearAllErrors]);

  const handleRetry = useCallback((_errorId: string) => {
    if (selectedLocation) {
      fetchWeatherData(selectedLocation, dateRange);
    }
  }, [selectedLocation, dateRange, fetchWeatherData]);

  // Mock weather data for demonstration
  const mockWeatherData: WeatherData = {
    temperature: {
      data: [
        { timestamp: new Date('2023-01-01'), temperature: 20.5 },
        { timestamp: new Date('2023-01-02'), temperature: 22.1 },
        { timestamp: new Date('2023-01-03'), temperature: 18.7 },
        { timestamp: new Date('2023-01-04'), temperature: 25.3 },
        { timestamp: new Date('2023-01-05'), temperature: 23.8 },
        { timestamp: new Date('2023-01-06'), temperature: 19.2 },
        { timestamp: new Date('2023-01-07'), temperature: 21.6 }
      ],
      unit: '°C',
      parameter: 'temperature'
    },
    precipitation: {
      data: [
        { timestamp: new Date('2023-01-01'), precipitation: 2.5 },
        { timestamp: new Date('2023-01-02'), precipitation: 0.0 },
        { timestamp: new Date('2023-01-03'), precipitation: 15.2 },
        { timestamp: new Date('2023-01-04'), precipitation: 3.1 },
        { timestamp: new Date('2023-01-05'), precipitation: 0.5 },
        { timestamp: new Date('2023-01-06'), precipitation: 8.7 },
        { timestamp: new Date('2023-01-07'), precipitation: 1.2 }
      ],
      unit: 'mm',
      parameter: 'precipitation'
    },
    windSpeed: {
      data: [
        { timestamp: new Date('2023-01-01'), windSpeed: 12.3 },
        { timestamp: new Date('2023-01-02'), windSpeed: 8.7 },
        { timestamp: new Date('2023-01-03'), windSpeed: 15.2 },
        { timestamp: new Date('2023-01-04'), windSpeed: 9.8 },
        { timestamp: new Date('2023-01-05'), windSpeed: 11.5 },
        { timestamp: new Date('2023-01-06'), windSpeed: 14.1 },
        { timestamp: new Date('2023-01-07'), windSpeed: 10.3 }
      ],
      unit: 'm/s',
      parameter: 'windSpeed'
    },
    airQuality: {
      data: [
        { timestamp: new Date('2023-01-01'), airQualityIndex: 45 },
        { timestamp: new Date('2023-01-02'), airQualityIndex: 38 },
        { timestamp: new Date('2023-01-03'), airQualityIndex: 52 },
        { timestamp: new Date('2023-01-04'), airQualityIndex: 41 },
        { timestamp: new Date('2023-01-05'), airQualityIndex: 47 },
        { timestamp: new Date('2023-01-06'), airQualityIndex: 55 },
        { timestamp: new Date('2023-01-07'), airQualityIndex: 43 }
      ],
      unit: 'AQI',
      parameter: 'airQuality'
    },
    probabilities: {
      highTemperatureProb: 0.15,
      heavyRainProb: 0.08,
      poorAirQualityProb: 0.12,
      highWindProb: 0.22
    }  };


  return (
    <ErrorBoundary>
      <div className="desktop-app-container cosmic-text-primary">
        {/* Loading Overlay */}
        <LoadingOverlay 
          isVisible={isLoading}
          message={loadingMessage}
        />

        {/* Error Notifications */}
        <ErrorNotification
          errors={errors}
          onDismiss={clearError}
          onRetry={handleRetry}
          onClearAll={clearAllErrors}
        />

        {/* Success Notifications */}
        <SuccessNotification
          messages={successMessages}
          onDismiss={dismissSuccessMessage}
        />

        {/* Desktop Application Frame */}
        <div className="desktop-window">
          {/* Title Bar - Desktop Style */}
          <div className="desktop-title-bar">
            <div className="flex items-center space-x-4">
              {/* Traffic Light Buttons */}
              <div className="flex space-x-2">
                <div className="w-3 h-3 rounded-full bg-red-500 hover:bg-red-400 transition-colors cursor-pointer"></div>
                <div className="w-3 h-3 rounded-full bg-yellow-500 hover:bg-yellow-400 transition-colors cursor-pointer"></div>
                <div className="w-3 h-3 rounded-full bg-green-500 hover:bg-green-400 transition-colors cursor-pointer"></div>
              </div>
              <div className="flex items-center space-x-3">
                <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                  <span className="text-white text-sm font-bold">🌍</span>
                </div>
                <h1 className="text-xl font-bold desktop-title-text">NASA Earth Dashboard</h1>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              {/* Connection Status */}
              <div className="flex items-center space-x-2 text-sm">
                <div className={`w-2 h-2 rounded-full ${
                  backendConnected === null 
                    ? 'bg-yellow-500 animate-pulse' 
                    : backendConnected 
                    ? 'bg-green-500 animate-pulse' 
                    : 'bg-red-500'
                }`}></div>
                <span className="text-slate-300">
                  {backendConnected === null 
                    ? 'Checking...' 
                    : backendConnected 
                    ? 'Live Data' 
                    : 'Demo Mode'}
                </span>
              </div>
              
              {/* Location Display */}
              {selectedLocation && (
                <div className="text-xs text-slate-400 bg-slate-700/50 px-3 py-1 rounded-full">
                  📍 {selectedLocation.lat.toFixed(4)}, {selectedLocation.lng.toFixed(4)}
                </div>
              )}
              
              {/* Navigation Tabs */}
              <div className="flex space-x-2">
                <button
                  onClick={() => setCurrentView('map')}
                  className={`desktop-nav-button flex items-center space-x-2 ${
                    currentView === 'map'
                      ? 'desktop-nav-button-active'
                      : 'desktop-nav-button-inactive'
                  }`}
                >
                  <span>🌍</span>
                  <span>Map View</span>
                </button>
                <button
                  onClick={() => setCurrentView('dashboard')}
                  disabled={!weatherData}
                  className={`desktop-nav-button flex items-center space-x-2 ${
                    currentView === 'dashboard'
                      ? 'desktop-nav-button-active'
                      : weatherData
                      ? 'desktop-nav-button-inactive'
                      : 'desktop-nav-button-disabled'
                  }`}
                >
                  <span>📊</span>
                  <span>Dashboard</span>
                  {!weatherData && <span className="text-xs opacity-60">(Select location first)</span>}
                </button>
                
                <button
                  onClick={() => setCurrentView('forecast')}
                  disabled={!selectedLocation}
                  className={`desktop-nav-button flex items-center space-x-2 ${
                    currentView === 'forecast'
                      ? 'desktop-nav-button-active'
                      : selectedLocation
                      ? 'desktop-nav-button-inactive'
                      : 'desktop-nav-button-disabled'
                  }`}
                >
                  <span>🔮</span>
                  <span>Forecast</span>
                  {!selectedLocation && <span className="text-xs opacity-60">(Select location first)</span>}
                </button>
              </div>
            </div>
          </div>

          {/* Main Content Area */}
          <div className="desktop-content-area">
            {/* Sidebar */}
            <div className="desktop-sidebar">
              {/* Location Search */}
              <div className="p-6 border-b border-slate-700/50">
                <h2 className="text-xl font-semibold mb-4">Location Search</h2>
                <LocationSearch
                  onLocationSelect={(location, name, boundingBox) => {
                    handleLocationSelect(location);
                    if (boundingBox) {
                      setSelectedArea(boundingBox);
                      setAreaName(name);
                    }
                  }}
                  onAreaSelect={(bounds, name) => {
                    setSelectedArea(bounds);
                    setAreaName(name);
                    // Calculate center point for location
                    const centerLat = (bounds[0] + bounds[1]) / 2;
                    const centerLng = (bounds[2] + bounds[3]) / 2;
                    handleLocationSelect({ lat: centerLat, lng: centerLng });
                  }}
                  placeholder="Search cities, countries, landmarks..."
                />
              </div>

              {/* Current Selection Info */}
              <div className="p-6 border-b border-slate-700/50">
                <h2 className="text-xl font-semibold mb-2">Current Selection</h2>
                
                {/* Point Selection */}
                {locationInfo && (
                  <div className="space-y-2 animate-slide-in-up mb-4">
                    <div className="flex items-center space-x-2">
                      <span className="text-blue-400">📍</span>
                      <span className="text-sm font-medium text-slate-300">Point:</span>
                    </div>
                    <p className="text-sm text-slate-300 ml-6">{locationInfo.name}</p>
                    <p className="text-xs text-slate-400 ml-6">
                      {locationInfo.latitude.toFixed(4)}, {locationInfo.longitude.toFixed(4)}
                    </p>
                  </div>
                )}

                {/* Area Selection */}
                {selectedArea && areaName && (
                  <div className="space-y-2 animate-slide-in-up mb-4">
                    <div className="flex items-center space-x-2">
                      <span className="text-green-400">🗺️</span>
                      <span className="text-sm font-medium text-slate-300">Area:</span>
                    </div>
                    <p className="text-sm text-slate-300 ml-6">{areaName}</p>
                    <p className="text-xs text-slate-400 ml-6">
                      {selectedArea[0].toFixed(2)}°S to {selectedArea[1].toFixed(2)}°N
                    </p>
                  </div>
                )}

                {/* Polygon Selection */}
                {selectedPolygon && selectedPolygon.length > 0 && (
                  <div className="space-y-2 animate-slide-in-up mb-4">
                    <div className="flex items-center space-x-2">
                      <span className="text-purple-400">⬟</span>
                      <span className="text-sm font-medium text-slate-300">Custom Area:</span>
                    </div>
                    <p className="text-sm text-slate-300 ml-6">{selectedPolygon.length} points</p>
                  </div>
                )}

                {!locationInfo && !selectedArea && !selectedPolygon && (
                  <p className="text-sm text-slate-400">Search or click on the map to select a location</p>
                )}
              </div>

              {/* Area Selection Tools */}
              <div className="border-b border-slate-700/50">
                <AreaSelector
                  onAreaSelect={(bounds, name) => {
                    setSelectedArea(bounds);
                    setAreaName(name);
                    // Calculate center point
                    const centerLat = (bounds[0] + bounds[1]) / 2;
                    const centerLng = (bounds[2] + bounds[3]) / 2;
                    handleLocationSelect({ lat: centerLat, lng: centerLng });
                  }}
                  onPolygonSelect={(polygon) => {
                    setSelectedPolygon(polygon);
                    if (polygon.length > 0) {
                      // Calculate centroid for location
                      const centerLat = polygon.reduce((sum, p) => sum + p.lat, 0) / polygon.length;
                      const centerLng = polygon.reduce((sum, p) => sum + p.lng, 0) / polygon.length;
                      handleLocationSelect({ lat: centerLat, lng: centerLng });
                    }
                  }}
                  selectedArea={selectedArea}
                  selectedPolygon={selectedPolygon}
                />
              </div>

              {/* Export Controls */}
              {weatherData && locationInfo && (
                <div className="p-6 border-b border-slate-700/50 animate-slide-in-up">
                  <DataExportButton
                    selectedLocation={selectedLocation || undefined}
                    dateRange={{
                      start: dateRange.startDate.toISOString().split('T')[0],
                      end: dateRange.endDate.toISOString().split('T')[0]
                    }}
                  />
                </div>
              )}

              {/* Chat Widget - Collapsible on smaller screens */}
              <div className="flex-1 flex flex-col min-h-0">
                <GeminiChatWidget
                  messages={chatMessages}
                  onMessageSend={async (message: string) => {
                    setIsChatLoading(true);
                    try {
                      // First check if backend is available
                      const healthResponse = await fetch('/health');
                      if (!healthResponse.ok) {
                        setBackendConnected(false);
                        throw new Error('Backend service unavailable');
                      }
                      setBackendConnected(true);

                      const response = await fetch('/api/gemini-chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                          query: message,
                          context: weatherData || {},
                          location: locationInfo || {}
                        })
                      });

                      if (!response.ok) {
                        if (response.status === 404) {
                          throw new Error('Chat endpoint not found');
                        } else if (response.status >= 500) {
                          throw new Error('Server error occurred');
                        } else {
                          throw new Error('Failed to send message');
                        }
                      }

                      const data = await response.json();
                      setChatMessages(prev => [...prev, 
                        { 
                          id: `user_${Date.now()}`,
                          content: message, 
                          sender: 'user' as const,
                          timestamp: new Date() 
                        },
                        { 
                          id: `assistant_${Date.now()}`,
                          content: data.response || data.message || 'No response received', 
                          sender: 'assistant' as const,
                          timestamp: new Date() 
                        }
                      ]);
                    } catch (error: any) {
                      console.error('Chat error:', error);
                      
                      // Add user message anyway
                      setChatMessages(prev => [...prev, 
                        { 
                          id: `user_${Date.now()}`,
                          content: message, 
                          sender: 'user' as const,
                          timestamp: new Date() 
                        },
                        { 
                          id: `assistant_${Date.now()}`,
                          content: `Sorry, I'm currently unavailable. ${error.message.includes('Backend service unavailable') ? 'Please start the backend server to enable AI chat.' : 'Please try again later.'}`, 
                          sender: 'assistant' as const,
                          timestamp: new Date() 
                        }
                      ]);
                      
                      let errorMessage = 'Failed to send chat message';
                      if (error.message.includes('Backend service unavailable')) {
                        errorMessage = 'AI chat requires backend service. Please start the backend server.';
                      }
                      
                      addError(error, errorMessage);
                    } finally {
                      setIsChatLoading(false);
                    }
                  }}
                  loading={isChatLoading}
                  weatherContext={weatherData || undefined}
                />
              </div>
            </div>

            {/* Main Content */}
            <div className="desktop-main-content">
              <main className="desktop-main-view">
                {currentView === 'map' ? (
                  <div className="desktop-map-container">
                    <MapPicker
                      onLocationSelect={handleLocationSelect}
                      onRegionSelect={(polygon) => {
                        handleRegionSelect(polygon);
                        setSelectedPolygon(polygon);
                      }}
                      onAreaSelect={(bounds) => {
                        setSelectedArea(bounds);
                      }}
                      initialLocation={selectedLocation || undefined}
                      selectedArea={selectedArea}
                      selectedPolygon={selectedPolygon}
                      className="desktop-map"
                    />
                    
                    {/* Desktop Action Buttons */}
                    {selectedLocation && (
                      <div className="desktop-action-button space-y-2">
                        <button
                          onClick={showWeatherDashboard}
                          className="desktop-primary-button block w-full"
                        >
                          View Weather 📊
                        </button>
                        <button
                          onClick={() => setCurrentView('forecast')}
                          className="desktop-primary-button block w-full bg-gradient-to-r from-purple-600 to-purple-700 hover:from-purple-700 hover:to-purple-800"
                        >
                          Statistical Forecast 🔮
                        </button>
                      </div>
                    )}
                  </div>
                ) : currentView === 'forecast' ? (
                  <div className="desktop-dashboard-container">
                    {selectedLocation && (
                      <div className="desktop-dashboard-content">
                        <div className="desktop-dashboard-header">
                          <button
                            onClick={() => setCurrentView('map')}
                            className="desktop-back-button"
                          >
                            <span>←</span>
                            <span>Back to Map</span>
                          </button>
                        </div>
                        
                        <div className="desktop-dashboard-grid">
                          <StatisticalForecast
                            location={selectedLocation}
                            targetDate={new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="desktop-dashboard-container">
                    {weatherData && locationInfo && (
                      <div className="desktop-dashboard-content">
                        <div className="desktop-dashboard-header">
                          <button
                            onClick={backToMap}
                            className="desktop-back-button"
                          >
                            <span>←</span>
                            <span>Back to Map</span>
                          </button>
                          
                          <div className="desktop-date-range">
                            <label className="desktop-label">Date Range:</label>
                            <div className="desktop-date-inputs">
                              <input
                                type="date"
                                value={dateRange.startDate.toISOString().split('T')[0]}
                                onChange={(e) => handleDateRangeChange({
                                  ...dateRange,
                                  startDate: new Date(e.target.value)
                                })}
                                className="desktop-date-input"
                              />
                              <span>to</span>
                              <input
                                type="date"
                                value={dateRange.endDate.toISOString().split('T')[0]}
                                onChange={(e) => handleDateRangeChange({
                                  ...dateRange,
                                  endDate: new Date(e.target.value)
                                })}
                                className="desktop-date-input"
                              />
                            </div>
                          </div>
                        </div>
                        
                        <div className="desktop-dashboard-grid">
                          <WeatherDashboard
                            data={weatherData}
                            location={locationInfo}
                            dateRange={dateRange}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </main>
            </div>
          </div>
        </div>

      </div>
    </ErrorBoundary>
  );
}

export default App;