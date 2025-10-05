import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import BatchExportModal from '../BatchExportModal';

// Mock fetch
const mockFetch = jest.fn();
global.fetch = mockFetch;

// Mock URL.createObjectURL and related APIs
Object.defineProperty(window, 'URL', {
  value: {
    createObjectURL: jest.fn(() => 'mock-url'),
    revokeObjectURL: jest.fn(),
  },
});

// Mock document.createElement for download
const mockAnchorElement = {
  href: '',
  download: '',
  click: jest.fn(),
};

const originalCreateElement = document.createElement;
document.createElement = jest.fn((tagName) => {
  if (tagName === 'a') {
    return mockAnchorElement as any;
  }
  return originalCreateElement.call(document, tagName);
});

describe('BatchExportModal', () => {
  const mockSavedLocations = [
    { id: '1', name: 'New York', latitude: 40.7128, longitude: -74.0060 },
    { id: '2', name: 'London', latitude: 51.5074, longitude: -0.1278 },
    { id: '3', name: 'Tokyo', latitude: 35.6762, longitude: 139.6503 }
  ];

  const mockOnClose = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    mockFetch.mockClear();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('does not render when isOpen is false', () => {
    render(
      <BatchExportModal
        isOpen={false}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    expect(screen.queryByText('Batch Export Weather Data')).not.toBeInTheDocument();
  });

  it('renders modal when isOpen is true', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    expect(screen.getByText('Batch Export Weather Data')).toBeInTheDocument();
  });

  it('displays saved locations', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    expect(screen.getByText('New York')).toBeInTheDocument();
    expect(screen.getByText('London')).toBeInTheDocument();
    expect(screen.getByText('Tokyo')).toBeInTheDocument();
    expect(screen.getByText('40.7128, -74.0060')).toBeInTheDocument();
  });

  it('allows selecting and deselecting saved locations', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    const newYorkCheckbox = screen.getByLabelText(/New York/);
    const londonCheckbox = screen.getByLabelText(/London/);

    // Initially none selected
    expect(screen.getByText('Saved Locations (0 selected)')).toBeInTheDocument();

    // Select New York
    fireEvent.click(newYorkCheckbox);
    expect(newYorkCheckbox).toBeChecked();
    expect(screen.getByText('Saved Locations (1 selected)')).toBeInTheDocument();

    // Select London
    fireEvent.click(londonCheckbox);
    expect(londonCheckbox).toBeChecked();
    expect(screen.getByText('Saved Locations (2 selected)')).toBeInTheDocument();

    // Deselect New York
    fireEvent.click(newYorkCheckbox);
    expect(newYorkCheckbox).not.toBeChecked();
    expect(screen.getByText('Saved Locations (1 selected)')).toBeInTheDocument();
  });

  it('parses custom locations correctly', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={[]}
      />
    );

    const textarea = screen.getByPlaceholderText(/Enter coordinates/);
    
    fireEvent.change(textarea, {
      target: { value: '40.7128,-74.0060\n51.5074,-0.1278\n35.6762,139.6503' }
    });

    expect(screen.getByText('✓ 3 valid locations found')).toBeInTheDocument();
  });

  it('handles invalid custom location formats', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={[]}
      />
    );

    const textarea = screen.getByPlaceholderText(/Enter coordinates/);
    
    fireEvent.change(textarea, {
      target: { value: 'invalid\n40.7128,-74.0060\n200,300' } // Invalid coordinates
    });

    expect(screen.getByText('✓ 1 valid locations found')).toBeInTheDocument();
  });

  it('allows selecting and deselecting parameters', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Check default selection
    expect(screen.getByText('Data Parameters (2 selected)')).toBeInTheDocument();
    
    const tempCheckbox = screen.getByLabelText(/Temperature/);
    const precipCheckbox = screen.getByLabelText(/Precipitation/);
    const windCheckbox = screen.getByLabelText(/Wind Speed/);
    const airQualityCheckbox = screen.getByLabelText(/Air Quality/);

    expect(tempCheckbox).toBeChecked();
    expect(precipCheckbox).toBeChecked();
    expect(windCheckbox).not.toBeChecked();
    expect(airQualityCheckbox).not.toBeChecked();

    // Add wind speed
    fireEvent.click(windCheckbox);
    expect(windCheckbox).toBeChecked();
    expect(screen.getByText('Data Parameters (3 selected)')).toBeInTheDocument();

    // Remove temperature
    fireEvent.click(tempCheckbox);
    expect(tempCheckbox).not.toBeChecked();
    expect(screen.getByText('Data Parameters (2 selected)')).toBeInTheDocument();
  });

  it('allows changing export format', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    const zipRadio = screen.getByDisplayValue('zip');
    const jsonRadio = screen.getByDisplayValue('json');

    // Default should be ZIP
    expect(zipRadio).toBeChecked();
    expect(jsonRadio).not.toBeChecked();

    // Change to JSON
    fireEvent.click(jsonRadio);
    expect(jsonRadio).toBeChecked();
    expect(zipRadio).not.toBeChecked();
  });

  it('updates date range correctly', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    const startDateInput = screen.getByLabelText('Start Date');
    const endDateInput = screen.getByLabelText('End Date');

    fireEvent.change(startDateInput, { target: { value: '2024-01-01' } });
    fireEvent.change(endDateInput, { target: { value: '2024-01-31' } });

    expect(startDateInput).toHaveValue('2024-01-01');
    expect(endDateInput).toHaveValue('2024-01-31');
  });

  it('shows correct total location count', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select 2 saved locations
    fireEvent.click(screen.getByLabelText(/New York/));
    fireEvent.click(screen.getByLabelText(/London/));

    // Add 1 custom location
    const textarea = screen.getByPlaceholderText(/Enter coordinates/);
    fireEvent.change(textarea, { target: { value: '35.6762,139.6503' } });

    // Should show total of 3 locations
    expect(screen.getByText('Export 3 Locations')).toBeInTheDocument();
    expect(screen.getByText('• Total locations: 3')).toBeInTheDocument();
  });

  it('prevents export with no locations selected', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    const exportButton = screen.getByText('Export 0 Locations');
    expect(exportButton).toBeDisabled();
  });

  it('shows error when trying to export more than 10 locations', async () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select all saved locations
    fireEvent.click(screen.getByLabelText(/New York/));
    fireEvent.click(screen.getByLabelText(/London/));
    fireEvent.click(screen.getByLabelText(/Tokyo/));

    // Add 8 more custom locations (total 11)
    const textarea = screen.getByPlaceholderText(/Enter coordinates/);
    fireEvent.change(textarea, {
      target: {
        value: Array.from({ length: 8 }, (_, i) => `${i + 1}.0,${i + 1}.0`).join('\n')
      }
    });

    const exportButton = screen.getByText('Export 11 Locations');
    fireEvent.click(exportButton);

    await waitFor(() => {
      expect(screen.getByText('Maximum 10 locations allowed per batch export')).toBeInTheDocument();
    });
  });

  it('shows error when no parameters are selected', async () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select a location
    fireEvent.click(screen.getByLabelText(/New York/));

    // Deselect all parameters
    fireEvent.click(screen.getByLabelText(/Temperature/));
    fireEvent.click(screen.getByLabelText(/Precipitation/));

    const exportButton = screen.getByText('Export 1 Locations');
    fireEvent.click(exportButton);

    await waitFor(() => {
      expect(screen.getByText('Please select at least one parameter to export')).toBeInTheDocument();
    });
  });

  it('starts batch export successfully', async () => {
    const mockJobResponse = {
      job_id: 'batch-job-123',
      status: 'processing',
      locations_count: 2
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockJobResponse)
    });

    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select locations
    fireEvent.click(screen.getByLabelText(/New York/));
    fireEvent.click(screen.getByLabelText(/London/));

    const exportButton = screen.getByText('Export 2 Locations');
    fireEvent.click(exportButton);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/export/batch'),
        expect.objectContaining({
          method: 'POST'
        })
      );
    });

    expect(screen.getByText('Exporting 2 locations...')).toBeInTheDocument();
  });

  it('handles batch export completion and download', async () => {
    const mockJobResponse = {
      job_id: 'batch-job-123',
      status: 'processing',
      locations_count: 1
    };

    const mockStatusResponse = {
      job_id: 'batch-job-123',
      status: 'completed',
      progress: 100,
      download_url: '/api/export/download/batch-job-123',
      filename: 'batch_export.zip',
      file_size: 2048
    };

    const mockBlob = new Blob(['test data'], { type: 'application/zip' });

    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockJobResponse)
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockStatusResponse)
      })
      .mockResolvedValueOnce({
        ok: true,
        blob: () => Promise.resolve(mockBlob)
      });

    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select location and start export
    fireEvent.click(screen.getByLabelText(/New York/));
    fireEvent.click(screen.getByText('Export 1 Locations'));

    // Wait for completion
    await waitFor(() => {
      expect(screen.getByText('Batch Export Complete!')).toBeInTheDocument();
    }, { timeout: 10000 });

    // Check download was triggered
    await waitFor(() => {
      expect(mockAnchorElement.click).toHaveBeenCalled();
    });

    // Modal should close after download
    expect(mockOnClose).toHaveBeenCalled();
  });

  it('closes modal when close button is clicked', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    fireEvent.click(screen.getByText('✕'));
    expect(mockOnClose).toHaveBeenCalled();
  });

  it('displays export summary correctly', () => {
    render(
      <BatchExportModal
        isOpen={true}
        onClose={mockOnClose}
        savedLocations={mockSavedLocations}
      />
    );

    // Select locations and parameters
    fireEvent.click(screen.getByLabelText(/New York/));
    fireEvent.click(screen.getByLabelText(/Wind Speed/));

    // Change date range
    const startDateInput = screen.getByLabelText('Start Date');
    const endDateInput = screen.getByLabelText('End Date');
    fireEvent.change(startDateInput, { target: { value: '2024-01-01' } });
    fireEvent.change(endDateInput, { target: { value: '2024-01-31' } });

    expect(screen.getByText('Export Summary:')).toBeInTheDocument();
    expect(screen.getByText('• Total locations: 1')).toBeInTheDocument();
    expect(screen.getByText('• Date range: 2024-01-01 to 2024-01-31')).toBeInTheDocument();
    expect(screen.getByText('• Parameters: temperature, precipitation, wind_speed')).toBeInTheDocument();
    expect(screen.getByText('• Format: ZIP')).toBeInTheDocument();
    expect(screen.getByText('• Estimated time: 30-60 seconds')).toBeInTheDocument();
  });
});