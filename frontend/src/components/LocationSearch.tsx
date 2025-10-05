import React, { useState, useEffect, useRef } from 'react';
import { LatLng } from '../types';

interface LocationSearchResult {
  display_name: string;
  lat: string;
  lon: string;
  place_id: string;
  type: string;
  importance: number;
  boundingbox?: [string, string, string, string]; // [south, north, west, east]
}

interface LocationSearchProps {
  onLocationSelect: (location: LatLng, name: string, boundingBox?: [number, number, number, number]) => void;
  onAreaSelect?: (bounds: [number, number, number, number], name: string) => void;
  className?: string;
  placeholder?: string;
}

const LocationSearch: React.FC<LocationSearchProps> = ({
  onLocationSelect,
  onAreaSelect,
  className = '',
  placeholder = 'Search for a location...'
}) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<LocationSearchResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const searchRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Debounced search
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (query.trim().length > 2) {
        searchLocations(query);
      } else {
        setResults([]);
        setIsOpen(false);
      }
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [query]);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(event.target as Node)) {
        setIsOpen(false);
        setSelectedIndex(-1);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const searchLocations = async (searchQuery: string) => {
    setIsLoading(true);
    try {
      // Using Nominatim API (OpenStreetMap) for geocoding
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(
          searchQuery
        )}&limit=8&addressdetails=1&extratags=1&namedetails=1`
      );

      if (response.ok) {
        const data: LocationSearchResult[] = await response.json();
        setResults(data);
        setIsOpen(data.length > 0);
        setSelectedIndex(-1);
      }
    } catch (error) {
      console.error('Location search error:', error);
      setResults([]);
      setIsOpen(false);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (!isOpen || results.length === 0) return;

    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        setSelectedIndex(prev => (prev < results.length - 1 ? prev + 1 : 0));
        break;
      case 'ArrowUp':
        event.preventDefault();
        setSelectedIndex(prev => (prev > 0 ? prev - 1 : results.length - 1));
        break;
      case 'Enter':
        event.preventDefault();
        if (selectedIndex >= 0 && selectedIndex < results.length) {
          selectLocation(results[selectedIndex]);
        }
        break;
      case 'Escape':
        setIsOpen(false);
        setSelectedIndex(-1);
        inputRef.current?.blur();
        break;
    }
  };

  const selectLocation = (result: LocationSearchResult) => {
    const lat = parseFloat(result.lat);
    const lon = parseFloat(result.lon);
    
    setQuery(result.display_name);
    setIsOpen(false);
    setSelectedIndex(-1);

    // Convert bounding box if available
    let boundingBox: [number, number, number, number] | undefined;
    if (result.boundingbox) {
      boundingBox = [
        parseFloat(result.boundingbox[0]), // south
        parseFloat(result.boundingbox[1]), // north
        parseFloat(result.boundingbox[2]), // west
        parseFloat(result.boundingbox[3])  // east
      ];
    }

    onLocationSelect({ lat, lng: lon }, result.display_name, boundingBox);
  };

  const selectArea = (result: LocationSearchResult) => {
    if (result.boundingbox && onAreaSelect) {
      const boundingBox: [number, number, number, number] = [
        parseFloat(result.boundingbox[0]), // south
        parseFloat(result.boundingbox[1]), // north
        parseFloat(result.boundingbox[2]), // west
        parseFloat(result.boundingbox[3])  // east
      ];
      
      setQuery(result.display_name);
      setIsOpen(false);
      setSelectedIndex(-1);
      
      onAreaSelect(boundingBox, result.display_name);
    }
  };

  const getLocationIcon = (type: string) => {
    switch (type) {
      case 'city':
      case 'town':
      case 'village':
        return '🏙️';
      case 'country':
        return '🌍';
      case 'state':
      case 'province':
        return '🗺️';
      case 'administrative':
        return '📍';
      default:
        return '📌';
    }
  };

  const formatLocationName = (displayName: string) => {
    // Truncate long names and show key parts
    const parts = displayName.split(', ');
    if (parts.length > 3) {
      return `${parts[0]}, ${parts[1]}, ${parts[parts.length - 1]}`;
    }
    return displayName;
  };

  return (
    <div ref={searchRef} className={`relative ${className}`}>
      {/* Search Input */}
      <div className="relative">
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (results.length > 0) setIsOpen(true);
          }}
          placeholder={placeholder}
          className="w-full px-4 py-3 pr-12 bg-slate-700/50 border border-slate-600/50 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
        />
        
        {/* Search Icon - Smaller and on the right */}
        <div className="absolute right-3 top-1/2 transform -translate-y-1/2">
          {isLoading ? (
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-500"></div>
          ) : (
            <svg className="w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          )}
        </div>

        {/* Clear Button - moved further right when query exists */}
        {query && (
          <button
            onClick={() => {
              setQuery('');
              setResults([]);
              setIsOpen(false);
              inputRef.current?.focus();
            }}
            className="absolute right-8 top-1/2 transform -translate-y-1/2 text-slate-400 hover:text-white transition-colors"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
      </div>

      {/* Search Results Dropdown */}
      {isOpen && results.length > 0 && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-slate-800 border border-slate-600/50 rounded-lg shadow-xl z-50 max-h-96 overflow-y-auto custom-scrollbar">
          {results.map((result, index) => (
            <div
              key={result.place_id}
              className={`group relative ${
                index === selectedIndex ? 'bg-slate-700' : 'hover:bg-slate-700/50'
              } transition-colors duration-150`}
            >
              {/* Main Location Button */}
              <button
                onClick={() => selectLocation(result)}
                className="w-full px-4 py-3 text-left flex items-start space-x-3"
              >
                <span className="text-lg mt-0.5 flex-shrink-0">
                  {getLocationIcon(result.type)}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="text-white font-medium truncate">
                    {formatLocationName(result.display_name)}
                  </div>
                  <div className="text-slate-400 text-sm mt-1">
                    {result.type} • {parseFloat(result.lat).toFixed(4)}, {parseFloat(result.lon).toFixed(4)}
                  </div>
                </div>
                <div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                  <span className="text-xs text-slate-400">Click to select point</span>
                </div>
              </button>

              {/* Area Selection Button */}
              {result.boundingbox && onAreaSelect && (
                <div className="border-t border-slate-700/50">
                  <button
                    onClick={() => selectArea(result)}
                    className="w-full px-4 py-2 text-left flex items-center space-x-2 text-sm text-slate-300 hover:text-white hover:bg-slate-600/30 transition-colors"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
                    </svg>
                    <span>Select as area/region</span>
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* No Results */}
      {isOpen && !isLoading && results.length === 0 && query.length > 2 && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-slate-800 border border-slate-600/50 rounded-lg shadow-xl z-50 p-4 text-center text-slate-400">
          <svg className="w-8 h-8 mx-auto mb-2 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <p>No locations found for "{query}"</p>
          <p className="text-xs mt-1">Try searching for a city, country, or landmark</p>
        </div>
      )}

      {/* Search Tips */}
      {query.length === 0 && (
        <div className="absolute top-full left-0 right-0 mt-2 text-xs text-slate-500 px-2">
          💡 Try searching for cities, countries, landmarks, or addresses
        </div>
      )}
    </div>
  );
};

export default LocationSearch;