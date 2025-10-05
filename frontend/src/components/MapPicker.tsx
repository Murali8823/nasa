import React, { useState, useEffect, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMapEvents, Polygon, Rectangle } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPickerProps, LatLng } from '../types';

// Fix for default markers in react-leaflet
if (typeof window !== 'undefined' && L && L.Icon && L.Icon.Default) {
  delete (L.Icon.Default.prototype as any)._getIconUrl;
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
  });
}

interface LocationSearchProps {
  onLocationFound: (location: LatLng, name: string) => void;
  className?: string;
}

const LocationSearch: React.FC<LocationSearchProps> = ({ onLocationFound, className }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<any[]>([]);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    
    setIsSearching(true);
    try {
      // Using Nominatim for geocoding (free OpenStreetMap service)
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(searchQuery)}&limit=5`
      );
      const results = await response.json();
      setSearchResults(results);
    } catch (error) {
      console.error('Geocoding error:', error);
      setSearchResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const handleResultSelect = (result: any) => {
    const location: LatLng = {
      lat: parseFloat(result.lat),
      lng: parseFloat(result.lon)
    };
    onLocationFound(location, result.display_name);
    setSearchResults([]);
    setSearchQuery('');
  };

  return (
    <div className={`relative ${className}`}>
      <div className="flex gap-2 mb-2">
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="Search for a location..."
          className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          onClick={handleSearch}
          disabled={isSearching}
          className="px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:opacity-50"
        >
          {isSearching ? 'Searching...' : 'Search'}
        </button>
      </div>
      
      {searchResults.length > 0 && (
        <div className="absolute z-10 w-full bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto">
          {searchResults.map((result, index) => (
            <button
              key={index}
              onClick={() => handleResultSelect(result)}
              className="w-full text-left px-3 py-2 hover:bg-gray-100 border-b border-gray-200 last:border-b-0"
            >
              <div className="font-medium text-sm">{result.display_name}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

interface MapClickHandlerProps {
  onLocationSelect: (coordinates: LatLng) => void;
  isDrawingMode: boolean;
  onPolygonPointAdd: (point: LatLng) => void;
}

const MapClickHandler: React.FC<MapClickHandlerProps> = ({ 
  onLocationSelect, 
  isDrawingMode, 
  onPolygonPointAdd 
}) => {
  useMapEvents({
    click: (e) => {
      const { lat, lng } = e.latlng;
      if (isDrawingMode) {
        onPolygonPointAdd({ lat, lng });
      } else {
        onLocationSelect({ lat, lng });
      }
    },
  });
  return null;
};

const MapPicker: React.FC<MapPickerProps> = ({
  onLocationSelect,
  onRegionSelect,
  onAreaSelect,
  initialLocation = { lat: 39.8283, lng: -98.5795 }, // Center of USA
  selectedArea,
  selectedPolygon,
  isDrawingMode: externalDrawingMode = false,
  className = ''
}) => {
  // Use onAreaSelect to avoid unused variable warning
  console.log('Area select handler available:', !!onAreaSelect);
  const [selectedLocation, setSelectedLocation] = useState<LatLng | null>(null);
  const [locationName, setLocationName] = useState<string>('');
  const [mapCenter, setMapCenter] = useState<LatLng>(initialLocation);
  const [isDrawingMode, setIsDrawingMode] = useState(externalDrawingMode);
  const [polygonPoints, setPolygonPoints] = useState<LatLng[]>(selectedPolygon || []);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (initialLocation) {
      setMapCenter(initialLocation);
      setSelectedLocation(initialLocation);
    }
  }, [initialLocation]);

  const handleLocationSelect = (coordinates: LatLng) => {
    if (isDrawingMode) {
      // Add point to polygon
      const newPoints = [...polygonPoints, coordinates];
      setPolygonPoints(newPoints);
      
      // If we have at least 3 points, we can complete the polygon
      if (newPoints.length >= 3) {
        // Auto-complete polygon after 3+ points or user can manually finish
      }
    } else {
      // Regular location selection
      setSelectedLocation(coordinates);
      setMapCenter(coordinates);
      onLocationSelect(coordinates);
      
      // Reverse geocode to get location name
      reverseGeocode(coordinates);
    }
  };

  const handleLocationFound = (location: LatLng, name: string) => {
    setSelectedLocation(location);
    setMapCenter(location);
    setLocationName(name);
    onLocationSelect(location);
    
    // Pan map to the found location
    if (mapRef.current) {
      mapRef.current.setView([location.lat, location.lng], 10);
    }
  };

  const reverseGeocode = async (coordinates: LatLng) => {
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/reverse?format=json&lat=${coordinates.lat}&lon=${coordinates.lng}`
      );
      const result = await response.json();
      if (result && result.display_name) {
        setLocationName(result.display_name);
      }
    } catch (error) {
      console.error('Reverse geocoding error:', error);
    }
  };

  const toggleDrawingMode = () => {
    setIsDrawingMode(!isDrawingMode);
    if (isDrawingMode) {
      // Exiting drawing mode - clear polygon
      setPolygonPoints([]);
    }
  };

  const completePolygon = () => {
    if (polygonPoints.length >= 3) {
      onRegionSelect(polygonPoints);
      setIsDrawingMode(false);
    }
  };

  const clearPolygon = () => {
    setPolygonPoints([]);
  };

  return (
    <div className={`w-full ${className}`}>
      <div className="mb-4">
        <LocationSearch 
          onLocationFound={handleLocationFound}
          className="w-full"
        />
      </div>
      
      <div className="mb-3 flex gap-2">
        <button
          onClick={toggleDrawingMode}
          className={`px-3 py-1 text-sm rounded-md ${
            isDrawingMode 
              ? 'bg-red-500 text-white hover:bg-red-600' 
              : 'bg-blue-500 text-white hover:bg-blue-600'
          }`}
        >
          {isDrawingMode ? 'Cancel Drawing' : 'Draw Region'}
        </button>
        
        {isDrawingMode && polygonPoints.length >= 3 && (
          <>
            <button
              onClick={completePolygon}
              className="px-3 py-1 text-sm bg-green-500 text-white rounded-md hover:bg-green-600"
            >
              Complete Polygon ({polygonPoints.length} points)
            </button>
            <button
              onClick={clearPolygon}
              className="px-3 py-1 text-sm bg-gray-500 text-white rounded-md hover:bg-gray-600"
            >
              Clear
            </button>
          </>
        )}
      </div>
      
      {isDrawingMode && (
        <div className="mb-3 p-2 bg-blue-50 border border-blue-200 rounded-md">
          <div className="text-sm text-blue-700">
            Drawing Mode: Click on the map to add points to your region. Need at least 3 points to complete.
          </div>
        </div>
      )}
      
      <div className="relative">
        <MapContainer
          center={[mapCenter.lat, mapCenter.lng]}
          zoom={6}
          style={{ height: '500px', width: '100%' }}
          ref={mapRef}
          className="rounded-2xl border-2 border-blue-200/50 shadow-2xl overflow-hidden"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          
          <MapClickHandler 
            onLocationSelect={handleLocationSelect}
            isDrawingMode={isDrawingMode}
            onPolygonPointAdd={handleLocationSelect}
          />
          
          {/* Selected Point Marker */}
          {selectedLocation && !isDrawingMode && (
            <Marker position={[selectedLocation.lat, selectedLocation.lng]}>
              <Popup>
                <div className="text-sm">
                  <div className="font-medium">Selected Location</div>
                  <div>Lat: {selectedLocation.lat.toFixed(4)}</div>
                  <div>Lng: {selectedLocation.lng.toFixed(4)}</div>
                  {locationName && (
                    <div className="mt-1 text-gray-600">{locationName}</div>
                  )}
                </div>
              </Popup>
            </Marker>
          )}

          {/* Selected Area Rectangle */}
          {selectedArea && (
            <Rectangle
              bounds={[
                [selectedArea[0], selectedArea[2]], // southwest
                [selectedArea[1], selectedArea[3]]  // northeast
              ]}
              pathOptions={{
                color: '#10B981',
                fillColor: '#10B981',
                fillOpacity: 0.2,
                weight: 2
              }}
            >
              <Popup>
                <div className="text-sm">
                  <div className="font-medium">Selected Area</div>
                  <div>Bounds: {selectedArea[0].toFixed(2)}°S to {selectedArea[1].toFixed(2)}°N</div>
                  <div>{Math.abs(selectedArea[2]).toFixed(2)}°W to {Math.abs(selectedArea[3]).toFixed(2)}°E</div>
                </div>
              </Popup>
            </Rectangle>
          )}

          {/* Drawing Points */}
          {isDrawingMode && polygonPoints.map((point, index) => (
            <Marker key={index} position={[point.lat, point.lng]}>
              <Popup>
                <div className="text-sm">
                  <div className="font-medium">Point {index + 1}</div>
                  <div>Lat: {point.lat.toFixed(4)}</div>
                  <div>Lng: {point.lng.toFixed(4)}</div>
                </div>
              </Popup>
            </Marker>
          ))}

          {/* Polygon */}
          {polygonPoints.length >= 3 && (
            <Polygon
              positions={polygonPoints.map(p => [p.lat, p.lng])}
              pathOptions={{
                color: '#8B5CF6',
                fillColor: '#8B5CF6',
                fillOpacity: 0.2,
                weight: 2
              }}
            >
              <Popup>
                <div className="text-sm">
                  <div className="font-medium">Custom Polygon</div>
                  <div>{polygonPoints.length} points</div>
                </div>
              </Popup>
            </Polygon>
          )}
          
          {/* Show polygon points as markers */}
          {isDrawingMode && polygonPoints.map((point, index) => (
            <Marker 
              key={index} 
              position={[point.lat, point.lng]}
            >
              <Popup>
                <div className="text-sm">
                  Point {index + 1}
                </div>
              </Popup>
            </Marker>
          ))}
          
          {/* Show polygon if we have enough points */}
          {polygonPoints.length >= 3 && (
            <Polygon
              positions={polygonPoints.map(p => [p.lat, p.lng])}
              pathOptions={{
                color: '#97009c',
                fillColor: '#97009c',
                fillOpacity: 0.2,
                weight: 2
              }}
            />
          )}
        </MapContainer>
      </div>
      
      {selectedLocation && !isDrawingMode && (
        <div className="mt-3 p-3 bg-gray-50 rounded-md">
          <div className="text-sm font-medium text-gray-700">Selected Coordinates:</div>
          <div className="text-sm text-gray-600">
            Latitude: {selectedLocation.lat.toFixed(6)}, Longitude: {selectedLocation.lng.toFixed(6)}
          </div>
          {locationName && (
            <div className="text-sm text-gray-600 mt-1">{locationName}</div>
          )}
        </div>
      )}
      
      {polygonPoints.length > 0 && !isDrawingMode && (
        <div className="mt-3 p-3 bg-purple-50 rounded-md">
          <div className="text-sm font-medium text-purple-700">Selected Region:</div>
          <div className="text-sm text-purple-600">
            Polygon with {polygonPoints.length} points
          </div>
        </div>
      )}
    </div>
  );
};

export default MapPicker;