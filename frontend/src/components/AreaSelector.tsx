import React, { useState } from 'react';
import { LatLng } from '../types';

interface AreaSelectorProps {
  onAreaSelect: (bounds: [number, number, number, number], name: string) => void;
  onPolygonSelect: (polygon: LatLng[]) => void;
  selectedArea?: [number, number, number, number] | null;
  selectedPolygon?: LatLng[] | null;
  className?: string;
}

interface PredefinedArea {
  name: string;
  bounds: [number, number, number, number]; // [south, north, west, east]
  description: string;
  icon: string;
}

const AreaSelector: React.FC<AreaSelectorProps> = ({
  onAreaSelect,
  onPolygonSelect,
  selectedArea,
  selectedPolygon,
  className = ''
}) => {
  const [isDrawingMode, setIsDrawingMode] = useState(false);
  const [drawingPoints, setDrawingPoints] = useState<LatLng[]>([]);

  // Predefined areas for quick selection
  const predefinedAreas: PredefinedArea[] = [
    {
      name: 'Continental United States',
      bounds: [24.396308, 49.384358, -125.0, -66.93457],
      description: 'Lower 48 states',
      icon: '🇺🇸'
    },
    {
      name: 'Europe',
      bounds: [34.5, 71.0, -25.0, 45.0],
      description: 'European continent',
      icon: '🇪🇺'
    },
    {
      name: 'Amazon Basin',
      bounds: [-20.0, 5.0, -80.0, -45.0],
      description: 'Amazon rainforest region',
      icon: '🌳'
    },
    {
      name: 'Sahara Desert',
      bounds: [15.0, 30.0, -15.0, 35.0],
      description: 'Sahara desert region',
      icon: '🏜️'
    },
    {
      name: 'Himalayan Region',
      bounds: [25.0, 40.0, 70.0, 105.0],
      description: 'Himalayan mountain range',
      icon: '🏔️'
    },
    {
      name: 'Great Lakes',
      bounds: [41.0, 49.0, -93.0, -76.0],
      description: 'North American Great Lakes',
      icon: '🏞️'
    },
    {
      name: 'Mediterranean',
      bounds: [30.0, 46.0, -6.0, 36.0],
      description: 'Mediterranean Sea region',
      icon: '🌊'
    },
    {
      name: 'Australian Outback',
      bounds: [-35.0, -10.0, 110.0, 155.0],
      description: 'Central Australia',
      icon: '🦘'
    }
  ];

  const handlePredefinedAreaSelect = (area: PredefinedArea) => {
    onAreaSelect(area.bounds, area.name);
  };

  const startDrawing = () => {
    setIsDrawingMode(true);
    setDrawingPoints([]);
  };

  const stopDrawing = () => {
    if (drawingPoints.length >= 3) {
      onPolygonSelect(drawingPoints);
    }
    setIsDrawingMode(false);
    setDrawingPoints([]);
  };

  const clearSelection = () => {
    onAreaSelect([0, 0, 0, 0], '');
    onPolygonSelect([]);
    setDrawingPoints([]);
    setIsDrawingMode(false);
  };

  const formatBounds = (bounds: [number, number, number, number]) => {
    const [south, north, west, east] = bounds;
    return `${south.toFixed(2)}°S to ${north.toFixed(2)}°N, ${Math.abs(west).toFixed(2)}°W to ${Math.abs(east).toFixed(2)}°E`;
  };

  return (
    <div className={`bg-slate-800/90 rounded-lg p-4 ${className}`}>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white">Area Selection</h3>
        {(selectedArea || selectedPolygon) && (
          <button
            onClick={clearSelection}
            className="text-sm text-slate-400 hover:text-white transition-colors"
          >
            Clear Selection
          </button>
        )}
      </div>

      {/* Selection Mode Buttons */}
      <div className="grid grid-cols-2 gap-2 mb-4">
        <button
          onClick={startDrawing}
          disabled={isDrawingMode}
          className={`p-3 rounded-lg border transition-all duration-200 ${
            isDrawingMode
              ? 'bg-blue-600 border-blue-500 text-white'
              : 'bg-slate-700/50 border-slate-600 text-slate-300 hover:bg-slate-600/50 hover:text-white'
          }`}
        >
          <div className="flex items-center space-x-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
            </svg>
            <span className="text-sm font-medium">
              {isDrawingMode ? 'Drawing...' : 'Draw Polygon'}
            </span>
          </div>
        </button>

        <button
          onClick={stopDrawing}
          disabled={!isDrawingMode || drawingPoints.length < 3}
          className="p-3 rounded-lg border bg-slate-700/50 border-slate-600 text-slate-300 hover:bg-slate-600/50 hover:text-white disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200"
        >
          <div className="flex items-center space-x-2">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            <span className="text-sm font-medium">Finish</span>
          </div>
        </button>
      </div>

      {/* Drawing Status */}
      {isDrawingMode && (
        <div className="mb-4 p-3 bg-blue-900/30 border border-blue-500/30 rounded-lg">
          <div className="flex items-center space-x-2 text-blue-300">
            <svg className="w-5 h-5 animate-pulse" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span className="text-sm">
              Click on the map to draw polygon points ({drawingPoints.length} points)
              {drawingPoints.length >= 3 && ' - Click "Finish" to complete'}
            </span>
          </div>
        </div>
      )}

      {/* Current Selection Display */}
      {selectedArea && selectedArea.some(coord => coord !== 0) && (
        <div className="mb-4 p-3 bg-green-900/30 border border-green-500/30 rounded-lg">
          <div className="text-green-300 text-sm">
            <div className="font-medium mb-1">Selected Area:</div>
            <div>{formatBounds(selectedArea)}</div>
          </div>
        </div>
      )}

      {selectedPolygon && selectedPolygon.length > 0 && (
        <div className="mb-4 p-3 bg-purple-900/30 border border-purple-500/30 rounded-lg">
          <div className="text-purple-300 text-sm">
            <div className="font-medium mb-1">Custom Polygon:</div>
            <div>{selectedPolygon.length} points selected</div>
          </div>
        </div>
      )}

      {/* Predefined Areas */}
      <div className="space-y-2">
        <h4 className="text-sm font-medium text-slate-300 mb-3">Quick Select Regions:</h4>
        <div className="grid grid-cols-1 gap-2 max-h-64 overflow-y-auto custom-scrollbar">
          {predefinedAreas.map((area) => (
            <button
              key={area.name}
              onClick={() => handlePredefinedAreaSelect(area)}
              className="p-3 text-left bg-slate-700/30 hover:bg-slate-600/50 border border-slate-600/30 hover:border-slate-500/50 rounded-lg transition-all duration-200 group"
            >
              <div className="flex items-start space-x-3">
                <span className="text-lg flex-shrink-0 group-hover:scale-110 transition-transform">
                  {area.icon}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="text-white font-medium text-sm truncate">
                    {area.name}
                  </div>
                  <div className="text-slate-400 text-xs mt-1">
                    {area.description}
                  </div>
                  <div className="text-slate-500 text-xs mt-1">
                    {formatBounds(area.bounds)}
                  </div>
                </div>
                <svg className="w-4 h-4 text-slate-400 group-hover:text-white transition-colors flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Instructions */}
      <div className="mt-4 p-3 bg-slate-700/20 rounded-lg">
        <div className="text-xs text-slate-400 space-y-1">
          <div className="font-medium text-slate-300 mb-2">How to select areas:</div>
          <div>• Use the search bar to find and select regions</div>
          <div>• Choose from predefined regions above</div>
          <div>• Draw custom polygons by clicking "Draw Polygon"</div>
          <div>• Click multiple points on the map, then "Finish"</div>
        </div>
      </div>
    </div>
  );
};

export default AreaSelector;