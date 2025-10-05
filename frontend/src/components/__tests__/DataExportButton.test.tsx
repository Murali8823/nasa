import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import DataExportButton from '../DataExportButton';
import { LatLng } from '../../types';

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

describe('DataExportButton', () => {
  const mockLocation: LatLng = { lat: 40.7128, lng: -74.0060 };
  const mockDateRange = {
    start: '2024-01-01',
    end: '2024-01-31'
  };

  beforeEach(() => {
    jest.clearAllMocks();
    mockFetch.mockClear();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('renders export button', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    expect(screen.getByText('Export Data')).toBeInTheDocument();
  });

  it('disables button when no location is selected', () => {
    render(
      <DataExportButton
        dateRange={mockDateRange}
      />
    );

    const button = screen.getByText('Export Data');
    expect(button).toBeDisabled();
  });

  it('disables button when no date range is provided', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
      />
    );

    const button = screen.getByText('Export Data');
    expect(button).toBeDisabled();
  });

  it('shows error when clicking without location or date range', () => {
    render(<DataExportButton />);

    const button = screen.getByText('Export Data');
    fireEvent.click(button);

    // Button should remain disabled and not open modal
    expect(button).toBeDisabled();
  });

  it('opens export modal when clicked with valid data', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    const button = screen.getByText('Export Data');
    fireEvent.click(button);

    expect(screen.getByText('Export Weather Data')).toBeInTheDocument();
    expect(screen.getByText('Location: 40.7128, -74.0060')).toBeInTheDocument();
    expect(screen.getByText('Date Range: 2024-01-01 to 2024-01-31')).toBeInTheDocument();
  });

  it('allows format selection in modal', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));

    // Check default format
    expect(screen.getByDisplayValue('csv')).toBeChecked();

    // Change to JSON
    fireEvent.click(screen.getByDisplayValue('json'));
    expect(screen.getByDisplayValue('json')).toBeChecked();
    expect(screen.getByDisplayValue('csv')).not.toBeChecked();
  });

  it('allows toggling export options', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));

    // Check default states
    const probabilitiesCheckbox = screen.getByLabelText(/Probability metrics/);
    const statisticsCheckbox = screen.getByLabelText(/Statistical summaries/);

    expect(probabilitiesCheckbox).toBeChecked();
    expect(statisticsCheckbox).not.toBeChecked();

    // Toggle statistics
    fireEvent.click(statisticsCheckbox);
    expect(statisticsCheckbox).toBeChecked();

    // Toggle probabilities
    fireEvent.click(probabilitiesCheckbox);
    expect(probabilitiesCheckbox).not.toBeChecked();
  });

  it('starts export when Start Export is clicked', async () => {
    const mockJobResponse = {
      job_id: 'test-job-123',
      status: 'processing',
      message: 'Export job started'
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockJobResponse)
    });

    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    fireEvent.click(screen.getByText('Start Export'));

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/export/weather-data'),
        expect.objectContaining({
          method: 'POST'
        })
      );
    });

    expect(screen.getByText('Exporting...')).toBeInTheDocument();
  });

  it('handles export API errors', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    fireEvent.click(screen.getByText('Start Export'));

    await waitFor(() => {
      expect(screen.getByText(/Network error/)).toBeInTheDocument();
    });
  });

  it('polls job status and handles completion', async () => {
    const mockJobResponse = {
      job_id: 'test-job-123',
      status: 'processing'
    };

    const mockStatusResponse = {
      job_id: 'test-job-123',
      status: 'completed',
      progress: 100,
      download_url: '/api/export/download/test-job-123',
      filename: 'test-export.csv',
      file_size: 1024
    };

    const mockBlob = new Blob(['test data'], { type: 'text/csv' });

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
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    fireEvent.click(screen.getByText('Start Export'));

    // Wait for job to complete
    await waitFor(() => {
      expect(screen.getByText('Export Complete!')).toBeInTheDocument();
    }, { timeout: 10000 });

    // Check that download was triggered
    await waitFor(() => {
      expect(mockAnchorElement.click).toHaveBeenCalled();
    });
  });

  it('handles job status polling errors', async () => {
    const mockJobResponse = {
      job_id: 'test-job-123',
      status: 'processing'
    };

    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockJobResponse)
      })
      .mockRejectedValueOnce(new Error('Status check failed'));

    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    fireEvent.click(screen.getByText('Start Export'));

    await waitFor(() => {
      expect(screen.getByText(/Failed to check export status/)).toBeInTheDocument();
    }, { timeout: 10000 });
  });

  it('handles failed export jobs', async () => {
    const mockJobResponse = {
      job_id: 'test-job-123',
      status: 'processing'
    };

    const mockFailedStatus = {
      job_id: 'test-job-123',
      status: 'failed',
      progress: 50,
      error: 'Export processing failed'
    };

    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockJobResponse)
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockFailedStatus)
      });

    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    fireEvent.click(screen.getByText('Start Export'));

    await waitFor(() => {
      expect(screen.getByText('Export Failed')).toBeInTheDocument();
      expect(screen.getByText('Export processing failed')).toBeInTheDocument();
    }, { timeout: 10000 });

    // Should show Try Again button
    expect(screen.getByText('Try Again')).toBeInTheDocument();
  });

  it('closes modal when cancel is clicked', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));
    expect(screen.getByText('Export Weather Data')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Cancel'));
    expect(screen.queryByText('Export Weather Data')).not.toBeInTheDocument();
  });

  it('shows correct parameter descriptions', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));

    expect(screen.getByText('Comma-separated values - Compatible with Excel and data analysis tools')).toBeInTheDocument();
    expect(screen.getByText('JavaScript Object Notation - Structured data format for APIs and applications')).toBeInTheDocument();
    expect(screen.getByText('Excel spreadsheet - Native Excel format with formatting')).toBeInTheDocument();
  });

  it('displays data preview correctly', () => {
    render(
      <DataExportButton
        selectedLocation={mockLocation}
        dateRange={mockDateRange}
      />
    );

    fireEvent.click(screen.getByText('Export Data'));

    expect(screen.getByText('Data Included:')).toBeInTheDocument();
    expect(screen.getByText('• Temperature measurements')).toBeInTheDocument();
    expect(screen.getByText('• Precipitation data')).toBeInTheDocument();
    expect(screen.getByText('• Wind speed readings')).toBeInTheDocument();
    expect(screen.getByText('• Air quality index')).toBeInTheDocument();
    expect(screen.getByText('• Extreme weather probabilities')).toBeInTheDocument();
  });
});