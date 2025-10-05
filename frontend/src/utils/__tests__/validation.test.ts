import {
  validateCoordinates,
  validateDateRange,
  validateWeatherParameters,
  validatePolygon,
  validateTemperature,
  validatePrecipitation,
  validateWindSpeed,
  validateAQI,
  validateProbability,
  validateUserQuery,
  validateLocationName,
  sanitizeInput,
  validateDataQuality,
  validateLocationInfo
} from '../validation';
import { LatLng, LocationInfo, DateRange, WeatherDataPoint } from '../../types';

describe('validateCoordinates', () => {
  test('should validate correct coordinates', () => {
    const result = validateCoordinates(40.7128, -74.0060);
    expect(result.isValid).toBe(true);
  });

  test('should reject invalid latitude', () => {
    const result = validateCoordinates(91.0, -74.0060);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Invalid latitude');
  });

  test('should reject invalid longitude', () => {
    const result = validateCoordinates(40.7128, 181.0);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Invalid longitude');
  });

  test('should accept boundary coordinates', () => {
    expect(validateCoordinates(90.0, 180.0).isValid).toBe(true);
    expect(validateCoordinates(-90.0, -180.0).isValid).toBe(true);
  });
});

describe('validateDateRange', () => {
  test('should validate correct date range', () => {
    const dateRange: DateRange = {
      startDate: new Date('2023-01-01'),
      endDate: new Date('2023-01-07')
    };
    const result = validateDateRange(dateRange);
    expect(result.isValid).toBe(true);
  });

  test('should reject start date after end date', () => {
    const dateRange: DateRange = {
      startDate: new Date('2023-01-07'),
      endDate: new Date('2023-01-01')
    };
    const result = validateDateRange(dateRange);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Start date must be before end date');
  });

  test('should reject future start date', () => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const nextWeek = new Date();
    nextWeek.setDate(nextWeek.getDate() + 7);

    const dateRange: DateRange = {
      startDate: tomorrow,
      endDate: nextWeek
    };
    const result = validateDateRange(dateRange);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Start date cannot be in the future');
  });

  test('should reject date range exceeding 10 years', () => {
    const dateRange: DateRange = {
      startDate: new Date('2010-01-01'),
      endDate: new Date('2025-01-01')
    };
    const result = validateDateRange(dateRange);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Date range cannot exceed 10 years');
  });
});

describe('validateWeatherParameters', () => {
  test('should validate correct parameters', () => {
    const result = validateWeatherParameters(['temperature', 'precipitation', 'wind_speed']);
    expect(result.isValid).toBe(true);
  });

  test('should reject invalid parameters', () => {
    const result = validateWeatherParameters(['temperature', 'invalid_param']);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Invalid parameters: invalid_param');
  });

  test('should reject empty parameter list', () => {
    const result = validateWeatherParameters([]);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('At least one parameter must be specified');
  });
});

describe('validatePolygon', () => {
  test('should validate correct polygon', () => {
    const polygon: LatLng[] = [
      { lat: 40.0, lng: -74.0 },
      { lat: 41.0, lng: -74.0 },
      { lat: 41.0, lng: -73.0 },
      { lat: 40.0, lng: -74.0 }
    ];
    const result = validatePolygon(polygon);
    expect(result.isValid).toBe(true);
  });

  test('should reject polygon with too few points', () => {
    const polygon: LatLng[] = [
      { lat: 40.0, lng: -74.0 },
      { lat: 41.0, lng: -74.0 }
    ];
    const result = validatePolygon(polygon);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Polygon must have at least 3 points');
  });

  test('should reject polygon with invalid coordinates', () => {
    const polygon: LatLng[] = [
      { lat: 91.0, lng: -74.0 },
      { lat: 41.0, lng: -74.0 },
      { lat: 41.0, lng: -73.0 },
      { lat: 91.0, lng: -74.0 }
    ];
    const result = validatePolygon(polygon);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Invalid coordinates at point 1');
  });

  test('should reject unclosed polygon', () => {
    const polygon: LatLng[] = [
      { lat: 40.0, lng: -74.0 },
      { lat: 41.0, lng: -74.0 },
      { lat: 41.0, lng: -73.0 },
      { lat: 40.0, lng: -73.0 }
    ];
    const result = validatePolygon(polygon);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Polygon must be closed');
  });
});

describe('validateTemperature', () => {
  test('should validate correct celsius temperature', () => {
    const result = validateTemperature(25.0, 'celsius');
    expect(result.isValid).toBe(true);
  });

  test('should validate correct fahrenheit temperature', () => {
    const result = validateTemperature(77.0, 'fahrenheit');
    expect(result.isValid).toBe(true);
  });

  test('should reject extreme celsius temperature', () => {
    const result = validateTemperature(70.0, 'celsius');
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('outside reasonable range');
  });

  test('should reject extreme fahrenheit temperature', () => {
    const result = validateTemperature(150.0, 'fahrenheit');
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('outside reasonable range');
  });
});

describe('validatePrecipitation', () => {
  test('should validate correct precipitation', () => {
    const result = validatePrecipitation(25.5);
    expect(result.isValid).toBe(true);
  });

  test('should reject negative precipitation', () => {
    const result = validatePrecipitation(-5.0);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Precipitation cannot be negative');
  });

  test('should reject excessive precipitation', () => {
    const result = validatePrecipitation(1500.0);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('exceeds maximum reasonable value');
  });
});

describe('validateWindSpeed', () => {
  test('should validate correct wind speed', () => {
    const result = validateWindSpeed(15.5);
    expect(result.isValid).toBe(true);
  });

  test('should reject negative wind speed', () => {
    const result = validateWindSpeed(-5.0);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Wind speed cannot be negative');
  });

  test('should reject excessive wind speed', () => {
    const result = validateWindSpeed(250.0);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('exceeds maximum possible value');
  });
});

describe('validateAQI', () => {
  test('should validate correct AQI', () => {
    const result = validateAQI(150);
    expect(result.isValid).toBe(true);
  });

  test('should reject negative AQI', () => {
    const result = validateAQI(-10);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('outside valid range');
  });

  test('should reject excessive AQI', () => {
    const result = validateAQI(600);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('outside valid range');
  });
});

describe('validateProbability', () => {
  test('should validate correct probability', () => {
    const result = validateProbability(0.75);
    expect(result.isValid).toBe(true);
  });

  test('should reject probability below 0', () => {
    const result = validateProbability(-0.1);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('must be between 0 and 1');
  });

  test('should reject probability above 1', () => {
    const result = validateProbability(1.5);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('must be between 0 and 1');
  });
});

describe('validateUserQuery', () => {
  test('should validate correct query', () => {
    const result = validateUserQuery("What's the weather like today?");
    expect(result.isValid).toBe(true);
  });

  test('should reject empty query', () => {
    const result = validateUserQuery('');
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Query cannot be empty');
  });

  test('should reject query that is too long', () => {
    const longQuery = 'x'.repeat(1001);
    const result = validateUserQuery(longQuery);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('exceeds maximum length');
  });

  test('should reject query with script tags', () => {
    const maliciousQuery = "Hello <script>alert('xss')</script>";
    const result = validateUserQuery(maliciousQuery);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('potentially harmful content');
  });
});

describe('validateLocationName', () => {
  test('should validate correct location name', () => {
    const result = validateLocationName('New York City');
    expect(result.isValid).toBe(true);
  });

  test('should reject empty name', () => {
    const result = validateLocationName('');
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Location name cannot be empty');
  });

  test('should reject name that is too long', () => {
    const longName = 'x'.repeat(201);
    const result = validateLocationName(longName);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('exceeds maximum length');
  });

  test('should reject name with invalid characters', () => {
    const result = validateLocationName('New York <script>');
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('contains invalid characters');
  });
});

describe('sanitizeInput', () => {
  test('should leave normal input unchanged', () => {
    const result = sanitizeInput('Hello World');
    expect(result).toBe('Hello World');
  });

  test('should remove HTML tags', () => {
    const result = sanitizeInput('Hello <b>World</b>');
    expect(result).toBe('Hello World');
  });

  test('should remove script tags', () => {
    const result = sanitizeInput("Hello <script>alert('xss')</script> World");
    expect(result).toBe('Hello  World');
  });

  test('should remove javascript protocol', () => {
    const result = sanitizeInput("Hello javascript:alert('xss') World");
    expect(result).toBe('Hello  World');
  });

  test('should remove event handlers', () => {
    const result = sanitizeInput('Hello onclick="alert(\'xss\')" World');
    expect(result).toBe('Hello  World');
  });
});

describe('validateDataQuality', () => {
  test('should validate good quality data', () => {
    const dataPoints: WeatherDataPoint[] = [
      {
        timestamp: new Date(),
        temperature: 25.0,
        precipitation: 0.0,
        windSpeed: 5.0,
        airQualityIndex: 50
      },
      {
        timestamp: new Date(),
        temperature: 26.0,
        precipitation: 5.0,
        windSpeed: 6.0,
        airQualityIndex: 55
      }
    ];
    const result = validateDataQuality(dataPoints);
    expect(result.isValid).toBe(true);
  });

  test('should reject empty data', () => {
    const result = validateDataQuality([]);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('No data points provided');
  });

  test('should reject data without timestamps', () => {
    const dataPoints = [
      { temperature: 25.0 }
    ] as WeatherDataPoint[];
    const result = validateDataQuality(dataPoints);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Missing timestamp');
  });

  test('should warn about missing data', () => {
    const dataPoints: WeatherDataPoint[] = [
      {
        timestamp: new Date(),
        temperature: 25.0
        // Missing other fields
      }
    ];
    const result = validateDataQuality(dataPoints);
    expect(result.isValid).toBe(true);
    expect(result.warnings).toBeDefined();
    expect(result.warnings!.length).toBeGreaterThan(0);
    expect(result.warnings![0]).toContain('Missing data detected');
  });
});

describe('validateLocationInfo', () => {
  test('should validate correct location info', () => {
    const location: LocationInfo = {
      latitude: 40.7128,
      longitude: -74.0060,
      name: 'New York City'
    };
    const result = validateLocationInfo(location);
    expect(result.isValid).toBe(true);
  });

  test('should reject location with invalid coordinates', () => {
    const location: LocationInfo = {
      latitude: 91.0,
      longitude: -74.0060,
      name: 'Invalid Location'
    };
    const result = validateLocationInfo(location);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Invalid latitude');
  });

  test('should reject location with invalid name', () => {
    const location: LocationInfo = {
      latitude: 40.7128,
      longitude: -74.0060,
      name: 'New York <script>'
    };
    const result = validateLocationInfo(location);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('contains invalid characters');
  });

  test('should reject location with invalid polygon', () => {
    const location: LocationInfo = {
      latitude: 40.7128,
      longitude: -74.0060,
      regionPolygon: [
        { lat: 40.0, lng: -74.0 },
        { lat: 41.0, lng: -74.0 }
        // Too few points
      ]
    };
    const result = validateLocationInfo(location);
    expect(result.isValid).toBe(false);
    expect(result.error).toContain('Polygon must have at least 3 points');
  });
});