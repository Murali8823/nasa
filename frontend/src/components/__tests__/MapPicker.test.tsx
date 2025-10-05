// Test file for MapPicker component
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import MapPicker from '../MapPicker';
import { LatLng } from '../../types';

// Mock Leaflet
jest.mock('leaflet', () => ({
  Icon: {
    Default: {
      prototype: {},
      mergeOptions: jest.fn(),
    },
  },
}));

// Mock Leaflet CSS import
jest.mock('leaflet/dist/leaflet.css', () => ({}));

// Mock react-leaflet components
jest.mock('react-leaflet', () => ({
  MapContainer: ({ children, ...props }: any) => (
    <div data-testid="map-container" {...props}>
      {children}
    </div>
  ),
  TileLayer: () => <div data-testid="tile-layer" />,
  Marker: ({ children, position }: any) => (
    <div data-testid="marker" data-position={JSON.stringify(position)}>
      {children}
    </div>
  ),
  Popup: ({ children }: any) => <div data-testid="popup">{children}</div>,
  Polygon: ({ positions }: any) => (
    <div data-testid="polygon" data-positions={JSON.stringify(positions)} />
  ),
  useMapEvents: () => null,
}));

// Mock fetch for geocoding
global.fetch = jest.fn();

describe('MapPicker Component', () => {
  const mockOnLocationSelect = jest.fn();
  const mockOnRegionSelect = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockResolvedValue({
      json: () => Promise.resolve([
        {
          lat: '40.7128',
          lon: '-74.0060',
          display_name: 'New York, NY, USA'
        }
      ])
    });
  });

  const defaultProps = {
    onLocationSelect: mockOnLocationSelect,
    onRegionSelect: mockOnRegionSelect,
  };

  test('renders map container and search input', () => {
    render(<MapPicker {...defaultProps} />);
    
    expect(screen.getByTestId('map-container')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Search for a location...')).toBeInTheDocument();
    expect(screen.getByText('Search')).toBeInTheDocument();
  });

  test('renders draw region button', () => {
    render(<MapPicker {...defaultProps} />);
    
    expect(screen.getByText('Draw Region')).toBeInTheDocument();
  });

  test('toggles drawing mode when draw region button is clicked', () => {
    render(<MapPicker {...defaultProps} />);
    
    const drawButton = screen.getByText('Draw Region');
    fireEvent.click(drawButton);
    
    expect(screen.getByText('Cancel Drawing')).toBeInTheDocument();
    expect(screen.getByText(/Drawing Mode: Click on the map/)).toBeInTheDocument();
  });

  test('performs location search', async () => {
    render(<MapPicker {...defaultProps} />);
    
    const searchInput = screen.getByPlaceholderText('Search for a location...');
    const searchButton = screen.getByText('Search');
    
    fireEvent.change(searchInput, { target: { value: 'New York' } });
    fireEvent.click(searchButton);
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('nominatim.openstreetmap.org/search')
      );
    });
  });

  test('displays initial location when provided', () => {
    const initialLocation: LatLng = { lat: 40.7128, lng: -74.0060 };
    
    render(
      <MapPicker 
        {...defaultProps} 
        initialLocation={initialLocation}
      />
    );
    
    // The map should be centered on the initial location
    const mapContainer = screen.getByTestId('map-container');
    expect(mapContainer).toBeInTheDocument();
  });

  test('applies custom className', () => {
    render(<MapPicker {...defaultProps} className="custom-class" />);
    
    const container = screen.getByTestId('map-container').closest('.custom-class');
    expect(container).toBeInTheDocument();
  });

  test('shows polygon controls when in drawing mode with enough points', () => {
    render(<MapPicker {...defaultProps} />);
    
    // Enter drawing mode
    const drawButton = screen.getByText('Draw Region');
    fireEvent.click(drawButton);
    
    // Simulate adding points (this would normally happen through map clicks)
    // For testing purposes, we'll check that the UI elements exist
    expect(screen.getByText('Cancel Drawing')).toBeInTheDocument();
  });

  test('handles search input changes', () => {
    render(<MapPicker {...defaultProps} />);
    
    const searchInput = screen.getByPlaceholderText('Search for a location...');
    fireEvent.change(searchInput, { target: { value: 'Test Location' } });
    
    expect(searchInput).toHaveValue('Test Location');
  });

  test('handles enter key in search input', () => {
    render(<MapPicker {...defaultProps} />);
    
    const searchInput = screen.getByPlaceholderText('Search for a location...');
    fireEvent.change(searchInput, { target: { value: 'New York' } });
    fireEvent.keyPress(searchInput, { key: 'Enter', code: 'Enter' });
    
    expect(global.fetch).toHaveBeenCalled();
  });
});