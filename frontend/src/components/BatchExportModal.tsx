import { useState } from 'react';
import { LatLng } from '../types';

interface BatchExportModalProps {
  isOpen: boolean;
  onClose: () => void;
  savedLocations?: Array<{
    id: string;
    name: string;
    latitude: number;
    longitude: number;
  }>;
}

interface BatchExportJob {
  job_id: string;
  status: 'processing' | 'completed' | 'failed';
  progress: number;
  locations_count: number;
  download_url?: string;
  filename?: string;
  file_size?: number;
  error?: string;
}

const BatchExportModal: React.FC<BatchExportModalProps> = ({
  isOpen,
  onClose,
  savedLocations = []
}) => {
  const [selectedLocations, setSelectedLocations] = useState<Set<string>>(new Set());
  const [customLocations, setCustomLocations] = useState<string>('');
  const [dateRange, setDateRange] = useState({
    start: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 30 days ago
    end: new Date().toISOString().split('T')[0] // today
  });
  const [exportFormat, setExportFormat] = useState<'zip' | 'json'>('zip');
  const [parameters, setParameters] = useState<Set<string>>(new Set(['temperature', 'precipitation']));
  const [isExporting, setIsExporting] = useState(false);
  const [exportJob, setExportJob] = useState<BatchExportJob | null>(null);
  const [error, setError] = useState<string | null>(null);

  const availableParameters = [
    { id: 'temperature', label: 'Temperature', description: 'Daily temperature readings' },
    { id: 'precipitation', label: 'Precipitation', description: 'Rainfall and precipitation data' },
    { id: 'wind_speed', label: 'Wind Speed', description: 'Wind speed measurements' },
    { id: 'air_quality', label: 'Air Quality', description: 'Air quality index values' }
  ];

  const handleLocationToggle = (locationId: string) => {
    const newSelected = new Set(selectedLocations);
    if (newSelected.has(locationId)) {
      newSelected.delete(locationId);
    } else {
      newSelected.add(locationId);
    }
    setSelectedLocations(newSelected);
  };

  const handleParameterToggle = (paramId: string) => {
    const newParams = new Set(parameters);
    if (newParams.has(paramId)) {
      newParams.delete(paramId);
    } else {
      newParams.add(paramId);
    }
    setParameters(newParams);
  };

  const parseCustomLocations = (input: string): LatLng[] => {
    const locations: LatLng[] = [];
    const lines = input.trim().split('\n');
    
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      
      // Try to parse lat,lon format
      const coords = trimmed.split(',');
      if (coords.length === 2) {
        const lat = parseFloat(coords[0].trim());
        const lng = parseFloat(coords[1].trim());
        
        if (!isNaN(lat) && !isNaN(lng) && lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180) {
          locations.push({ lat, lng });
        }
      }
    }
    
    return locations;
  };

  const getAllSelectedLocations = (): string => {
    const locations: string[] = [];
    
    // Add saved locations
    savedLocations.forEach(location => {
      if (selectedLocations.has(location.id)) {
        locations.push(`${location.latitude},${location.longitude}`);
      }
    });
    
    // Add custom locations
    const customLocs = parseCustomLocations(customLocations);
    customLocs.forEach(loc => {
      locations.push(`${loc.lat},${loc.lng}`);
    });
    
    return locations.join(';');
  };

  const getTotalLocationCount = (): number => {
    const savedCount = Array.from(selectedLocations).length;
    const customCount = parseCustomLocations(customLocations).length;
    return savedCount + customCount;
  };

  const startBatchExport = async () => {
    const locationString = getAllSelectedLocations();
    const totalLocations = getTotalLocationCount();
    
    if (totalLocations === 0) {
      setError('Please select at least one location');
      return;
    }
    
    if (totalLocations > 10) {
      setError('Maximum 10 locations allowed per batch export');
      return;
    }
    
    if (parameters.size === 0) {
      setError('Please select at least one parameter to export');
      return;
    }

    setIsExporting(true);
    setError(null);

    try {
      const params = new URLSearchParams({
        locations: locationString,
        start_date: dateRange.start,
        end_date: dateRange.end,
        format: exportFormat,
        parameters: Array.from(parameters).join(',')
      });

      const response = await fetch(`/api/export/batch?${params}`, {
        method: 'POST'
      });

      if (!response.ok) {
        throw new Error(`Batch export failed: ${response.statusText}`);
      }

      const jobData = await response.json();
      setExportJob({
        job_id: jobData.job_id,
        status: 'processing',
        progress: 0,
        locations_count: jobData.locations_count
      });

      // Start polling for job status
      pollJobStatus(jobData.job_id);

    } catch (error: any) {
      console.error('Batch export error:', error);
      setError(error.message || 'Failed to start batch export');
      setIsExporting(false);
    }
  };

  const pollJobStatus = async (jobId: string) => {
    const maxAttempts = 120; // 10 minutes max for batch jobs
    let attempts = 0;

    const poll = async () => {
      try {
        const response = await fetch(`/api/export/status/${jobId}`);
        if (!response.ok) {
          throw new Error('Failed to check export status');
        }

        const jobStatus: BatchExportJob = await response.json();
        setExportJob(jobStatus);

        if (jobStatus.status === 'completed') {
          setIsExporting(false);
          // Auto-download the file
          if (jobStatus.download_url) {
            downloadFile(jobId, jobStatus.filename || 'batch_export');
          }
        } else if (jobStatus.status === 'failed') {
          setError(jobStatus.error || 'Batch export failed');
          setIsExporting(false);
        } else if (attempts < maxAttempts) {
          attempts++;
          setTimeout(poll, 5000); // Poll every 5 seconds
        } else {
          setError('Export timeout - please try again');
          setIsExporting(false);
        }
      } catch (error: any) {
        console.error('Polling error:', error);
        setError('Failed to check export status');
        setIsExporting(false);
      }
    };

    poll();
  };

  const downloadFile = async (jobId: string, filename: string) => {
    try {
      const response = await fetch(`/api/export/download/${jobId}`);
      if (!response.ok) {
        throw new Error('Failed to download file');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      // Close modal after successful download
      onClose();
      setExportJob(null);
    } catch (error: any) {
      console.error('Download error:', error);
      setError('Failed to download file');
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-semibold text-gray-800">Batch Export Weather Data</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            disabled={isExporting}
          >
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="p-6">
          {/* Export Progress */}
          {exportJob && (
            <div className="mb-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-gray-700">
                  {exportJob.status === 'processing' ? `Exporting ${exportJob.locations_count} locations...` : 
                   exportJob.status === 'completed' ? 'Batch Export Complete!' : 
                   'Batch Export Failed'}
                </span>
                <span className="text-sm text-gray-500">{exportJob.progress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className={`h-2 rounded-full transition-all duration-300 ${
                    exportJob.status === 'failed' ? 'bg-red-500' : 
                    exportJob.status === 'completed' ? 'bg-green-500' : 'bg-blue-500'
                  }`}
                  style={{ width: `${exportJob.progress}%` }}
                ></div>
              </div>
              {exportJob.status === 'completed' && exportJob.file_size && (
                <div className="mt-2 text-sm text-gray-600">
                  File size: {formatFileSize(exportJob.file_size)}
                </div>
              )}
            </div>
          )}

          {/* Error Display */}
          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
              <div className="flex items-center">
                <span className="text-red-500 mr-2">⚠️</span>
                <span className="text-red-700 text-sm">{error}</span>
              </div>
            </div>
          )}

          {/* Configuration */}
          {!exportJob && (
            <div className="space-y-6">
              {/* Date Range */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Date Range
                </label>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">Start Date</label>
                    <input
                      type="date"
                      value={dateRange.start}
                      onChange={(e) => setDateRange(prev => ({ ...prev, start: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-500 mb-1">End Date</label>
                    <input
                      type="date"
                      value={dateRange.end}
                      onChange={(e) => setDateRange(prev => ({ ...prev, end: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                </div>
              </div>

              {/* Saved Locations */}
              {savedLocations.length > 0 && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Saved Locations ({Array.from(selectedLocations).length} selected)
                  </label>
                  <div className="max-h-32 overflow-y-auto border border-gray-200 rounded-md">
                    {savedLocations.map((location) => (
                      <label key={location.id} className="flex items-center p-2 hover:bg-gray-50 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={selectedLocations.has(location.id)}
                          onChange={() => handleLocationToggle(location.id)}
                          className="mr-3"
                        />
                        <div className="flex-1">
                          <div className="text-sm font-medium text-gray-800">{location.name}</div>
                          <div className="text-xs text-gray-500">
                            {location.latitude.toFixed(4)}, {location.longitude.toFixed(4)}
                          </div>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              {/* Custom Locations */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Additional Locations
                </label>
                <textarea
                  value={customLocations}
                  onChange={(e) => setCustomLocations(e.target.value)}
                  placeholder="Enter coordinates, one per line:&#10;40.7128,-74.0060&#10;51.5074,-0.1278&#10;35.6762,139.6503"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm font-mono"
                  rows={4}
                />
                <div className="mt-1 text-xs text-gray-500">
                  Format: latitude,longitude (one per line). Max 10 total locations.
                  {parseCustomLocations(customLocations).length > 0 && (
                    <span className="text-green-600 ml-2">
                      ✓ {parseCustomLocations(customLocations).length} valid locations found
                    </span>
                  )}
                </div>
              </div>

              {/* Parameters */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Data Parameters ({parameters.size} selected)
                </label>
                <div className="space-y-2">
                  {availableParameters.map((param) => (
                    <label key={param.id} className="flex items-start">
                      <input
                        type="checkbox"
                        checked={parameters.has(param.id)}
                        onChange={() => handleParameterToggle(param.id)}
                        className="mt-1 mr-3"
                      />
                      <div>
                        <div className="text-sm font-medium text-gray-800">{param.label}</div>
                        <div className="text-xs text-gray-600">{param.description}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>

              {/* Export Format */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Export Format
                </label>
                <div className="space-y-2">
                  <label className="flex items-start">
                    <input
                      type="radio"
                      name="format"
                      value="zip"
                      checked={exportFormat === 'zip'}
                      onChange={(e) => setExportFormat(e.target.value as any)}
                      className="mt-1 mr-3"
                    />
                    <div>
                      <div className="text-sm font-medium text-gray-800">ZIP Archive</div>
                      <div className="text-xs text-gray-600">
                        Separate JSON file for each location, compressed in a ZIP file
                      </div>
                    </div>
                  </label>
                  <label className="flex items-start">
                    <input
                      type="radio"
                      name="format"
                      value="json"
                      checked={exportFormat === 'json'}
                      onChange={(e) => setExportFormat(e.target.value as any)}
                      className="mt-1 mr-3"
                    />
                    <div>
                      <div className="text-sm font-medium text-gray-800">Single JSON</div>
                      <div className="text-xs text-gray-600">
                        All locations combined in one JSON file
                      </div>
                    </div>
                  </label>
                </div>
              </div>

              {/* Summary */}
              <div className="bg-blue-50 p-3 rounded-md">
                <h4 className="text-sm font-medium text-blue-800 mb-2">Export Summary:</h4>
                <ul className="text-xs text-blue-700 space-y-1">
                  <li>• Total locations: {getTotalLocationCount()}</li>
                  <li>• Date range: {dateRange.start} to {dateRange.end}</li>
                  <li>• Parameters: {Array.from(parameters).join(', ')}</li>
                  <li>• Format: {exportFormat.toUpperCase()}</li>
                  <li>• Estimated time: {getTotalLocationCount() * 30}-{getTotalLocationCount() * 60} seconds</li>
                </ul>
              </div>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex space-x-3 mt-6">
            {!exportJob ? (
              <>
                <button
                  onClick={startBatchExport}
                  disabled={isExporting || getTotalLocationCount() === 0}
                  className="flex-1 px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {isExporting ? (
                    <div className="flex items-center justify-center">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                      Starting Export...
                    </div>
                  ) : (
                    `Export ${getTotalLocationCount()} Locations`
                  )}
                </button>
                <button
                  onClick={onClose}
                  className="px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 transition-colors"
                >
                  Cancel
                </button>
              </>
            ) : exportJob.status === 'completed' ? (
              <>
                <button
                  onClick={() => downloadFile(exportJob.job_id, exportJob.filename || 'batch_export')}
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                >
                  Download Again
                </button>
                <button
                  onClick={() => {
                    onClose();
                    setExportJob(null);
                  }}
                  className="px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 transition-colors"
                >
                  Close
                </button>
              </>
            ) : exportJob.status === 'failed' ? (
              <>
                <button
                  onClick={() => {
                    setExportJob(null);
                    setError(null);
                  }}
                  className="flex-1 px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors"
                >
                  Try Again
                </button>
                <button
                  onClick={() => {
                    onClose();
                    setExportJob(null);
                    setError(null);
                  }}
                  className="px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 transition-colors"
                >
                  Close
                </button>
              </>
            ) : (
              <button
                onClick={() => {
                  onClose();
                  setExportJob(null);
                }}
                className="w-full px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 transition-colors"
                disabled={isExporting}
              >
                Cancel Export
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default BatchExportModal;