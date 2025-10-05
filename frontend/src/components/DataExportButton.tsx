import { useState } from 'react';
import { LatLng } from '../types';

interface DataExportButtonProps {
  selectedLocation?: LatLng;
  dateRange?: {
    start: string;
    end: string;
  };
  disabled?: boolean;
  className?: string;
}

interface ExportJob {
  job_id: string;
  status: 'processing' | 'completed' | 'failed';
  progress: number;
  download_url?: string;
  filename?: string;
  file_size?: number;
  error?: string;
}

const DataExportButton: React.FC<DataExportButtonProps> = ({
  selectedLocation,
  dateRange,
  disabled = false,
  className = ''
}) => {
  const [isExporting, setIsExporting] = useState(false);
  const [showExportModal, setShowExportModal] = useState(false);
  const [exportFormat, setExportFormat] = useState<'csv' | 'json' | 'xlsx'>('csv');
  const [includeStatistics, setIncludeStatistics] = useState(false);
  const [includeProbabilities, setIncludeProbabilities] = useState(true);
  const [exportJob, setExportJob] = useState<ExportJob | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExportClick = () => {
    if (!selectedLocation || !dateRange) {
      setError('Please select a location and date range first');
      return;
    }
    setShowExportModal(true);
    setError(null);
  };

  const startExport = async () => {
    if (!selectedLocation || !dateRange) return;

    setIsExporting(true);
    setError(null);

    try {
      const params = new URLSearchParams({
        lat: selectedLocation.lat.toString(),
        lon: selectedLocation.lng.toString(),
        start_date: dateRange.start,
        end_date: dateRange.end,
        format: exportFormat,
        include_statistics: includeStatistics.toString(),
        include_probabilities: includeProbabilities.toString(),
        parameters: 'temperature,precipitation,wind_speed,air_quality'
      });

      const response = await fetch(`/api/export/weather-data?${params}`, {
        method: 'POST'
      });

      if (!response.ok) {
        throw new Error(`Export failed: ${response.statusText}`);
      }

      const jobData = await response.json();
      setExportJob({
        job_id: jobData.job_id,
        status: 'processing',
        progress: 0
      });

      // Start polling for job status
      pollJobStatus(jobData.job_id);

    } catch (error: any) {
      console.error('Export error:', error);
      setError(error.message || 'Failed to start export');
      setIsExporting(false);
    }
  };

  const pollJobStatus = async (jobId: string) => {
    const maxAttempts = 60; // 5 minutes max
    let attempts = 0;

    const poll = async () => {
      try {
        const response = await fetch(`/api/export/status/${jobId}`);
        if (!response.ok) {
          throw new Error('Failed to check export status');
        }

        const jobStatus: ExportJob = await response.json();
        setExportJob(jobStatus);

        if (jobStatus.status === 'completed') {
          setIsExporting(false);
          // Auto-download the file
          if (jobStatus.download_url) {
            downloadFile(jobId, jobStatus.filename || 'export');
          }
        } else if (jobStatus.status === 'failed') {
          setError(jobStatus.error || 'Export failed');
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
      setShowExportModal(false);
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

  const getFormatDescription = (format: string): string => {
    switch (format) {
      case 'csv':
        return 'Comma-separated values - Compatible with Excel and data analysis tools';
      case 'json':
        return 'JavaScript Object Notation - Structured data format for APIs and applications';
      case 'xlsx':
        return 'Excel spreadsheet - Native Excel format with formatting';
      default:
        return '';
    }
  };

  return (
    <>
      <button
        onClick={handleExportClick}
        disabled={disabled || !selectedLocation || !dateRange}
        className={`inline-flex items-center px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${className}`}
      >
        <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        Export Data
      </button>

      {/* Export Modal */}
      {showExportModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full max-h-[90vh] overflow-y-auto">
            {/* Header */}
            <div className="flex items-center justify-between p-6 border-b border-gray-200">
              <h2 className="text-xl font-semibold text-gray-800">Export Weather Data</h2>
              <button
                onClick={() => {
                  setShowExportModal(false);
                  setExportJob(null);
                  setError(null);
                }}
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
                      {exportJob.status === 'processing' ? 'Exporting...' : 
                       exportJob.status === 'completed' ? 'Export Complete!' : 
                       'Export Failed'}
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

              {/* Export Configuration */}
              {!exportJob && (
                <div className="space-y-4">
                  {/* Location and Date Info */}
                  <div className="bg-gray-50 p-3 rounded-md">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Export Details</h3>
                    {selectedLocation && (
                      <p className="text-sm text-gray-600">
                        Location: {selectedLocation.lat.toFixed(4)}, {selectedLocation.lng.toFixed(4)}
                      </p>
                    )}
                    {dateRange && (
                      <p className="text-sm text-gray-600">
                        Date Range: {dateRange.start} to {dateRange.end}
                      </p>
                    )}
                  </div>

                  {/* Format Selection */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Export Format
                    </label>
                    <div className="space-y-2">
                      {(['csv', 'json', 'xlsx'] as const).map((format) => (
                        <label key={format} className="flex items-start">
                          <input
                            type="radio"
                            name="format"
                            value={format}
                            checked={exportFormat === format}
                            onChange={(e) => setExportFormat(e.target.value as any)}
                            className="mt-1 mr-3"
                          />
                          <div>
                            <div className="text-sm font-medium text-gray-800">
                              {format.toUpperCase()}
                            </div>
                            <div className="text-xs text-gray-600">
                              {getFormatDescription(format)}
                            </div>
                          </div>
                        </label>
                      ))}
                    </div>
                  </div>

                  {/* Options */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Include Options
                    </label>
                    <div className="space-y-2">
                      <label className="flex items-center">
                        <input
                          type="checkbox"
                          checked={includeProbabilities}
                          onChange={(e) => setIncludeProbabilities(e.target.checked)}
                          className="mr-2"
                        />
                        <span className="text-sm text-gray-700">
                          Probability metrics for extreme weather events
                        </span>
                      </label>
                      <label className="flex items-center">
                        <input
                          type="checkbox"
                          checked={includeStatistics}
                          onChange={(e) => setIncludeStatistics(e.target.checked)}
                          className="mr-2"
                        />
                        <span className="text-sm text-gray-700">
                          Statistical summaries and aggregations
                        </span>
                      </label>
                    </div>
                  </div>

                  {/* Data Preview */}
                  <div className="bg-blue-50 p-3 rounded-md">
                    <h4 className="text-sm font-medium text-blue-800 mb-1">Data Included:</h4>
                    <ul className="text-xs text-blue-700 space-y-1">
                      <li>• Temperature measurements</li>
                      <li>• Precipitation data</li>
                      <li>• Wind speed readings</li>
                      <li>• Air quality index</li>
                      {includeProbabilities && <li>• Extreme weather probabilities</li>}
                      {includeStatistics && <li>• Statistical summaries</li>}
                    </ul>
                  </div>
                </div>
              )}

              {/* Action Buttons */}
              <div className="flex space-x-3 mt-6">
                {!exportJob ? (
                  <>
                    <button
                      onClick={startExport}
                      disabled={isExporting}
                      className="flex-1 px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    >
                      {isExporting ? (
                        <div className="flex items-center justify-center">
                          <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                          Starting Export...
                        </div>
                      ) : (
                        'Start Export'
                      )}
                    </button>
                    <button
                      onClick={() => setShowExportModal(false)}
                      className="px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 transition-colors"
                    >
                      Cancel
                    </button>
                  </>
                ) : exportJob.status === 'completed' ? (
                  <>
                    <button
                      onClick={() => downloadFile(exportJob.job_id, exportJob.filename || 'export')}
                      className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                    >
                      Download Again
                    </button>
                    <button
                      onClick={() => {
                        setShowExportModal(false);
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
                        setShowExportModal(false);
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
                      setShowExportModal(false);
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
      )}
    </>
  );
};

export default DataExportButton;