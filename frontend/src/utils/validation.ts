import { LatLng, LocationInfo, DateRange, ValidationResult, WeatherDataPoint } from '../types';

/**
 * Validate latitude and longitude coordinates
 */
export const validateCoordinates = (lat: number, lng: number): ValidationResult => {
  if (lat < -90 || lat > 90) {
    return { isValid: false, error: `Invalid latitude: ${lat}. Must be between -90 and 90.` };
  }
  
  if (lng < -180 || lng > 180) {
    return { isValid: false, error: `Invalid longitude: ${lng}. Must be between -180 and 180.` };
  }
  
  return { isValid: true };
};

/**
 * Validate date range for weather data queries
 */
export const validateDateRange = (dateRange: DateRange): ValidationResult => {
  const { startDate, endDate } = dateRange;
  const now = new Date();
  
  if (startDate >= endDate) {
    return { isValid: false, error: 'Start date must be before end date.' };
  }
  
  if (startDate > now) {
    return { isValid: false, error: 'Start date cannot be in the future.' };
  }
  
  // Check if date range is too large (more than 10 years)
  const daysDiff = Math.floor((endDate.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24));
  if (daysDiff > 3650) {
    return { isValid: false, error: 'Date range cannot exceed 10 years.' };
  }
  
  return { isValid: true };
};

/**
 * Validate weather parameters
 */
export const validateWeatherParameters = (parameters: string[]): ValidationResult => {
  const validParameters = new Set([
    'temperature', 'precipitation', 'wind_speed', 'air_quality',
    'humidity', 'pressure', 'solar_radiation', 'cloud_cover'
  ]);
  
  const invalidParams = parameters.filter(param => !validParameters.has(param));
  
  if (invalidParams.length > 0) {
    return { 
      isValid: false, 
      error: `Invalid parameters: ${invalidParams.join(', ')}` 
    };
  }
  
  if (parameters.length === 0) {
    return { isValid: false, error: 'At least one parameter must be specified.' };
  }
  
  return { isValid: true };
};

/**
 * Validate polygon coordinates for region selection
 */
export const validatePolygon = (polygon: LatLng[]): ValidationResult => {
  if (polygon.length < 3) {
    return { isValid: false, error: 'Polygon must have at least 3 points.' };
  }
  
  // Validate each coordinate
  for (let i = 0; i < polygon.length; i++) {
    const coordValidation = validateCoordinates(polygon[i].lat, polygon[i].lng);
    if (!coordValidation.isValid) {
      return { 
        isValid: false, 
        error: `Invalid coordinates at point ${i + 1}: ${coordValidation.error}` 
      };
    }
  }
  
  // Check if polygon is closed (first and last points are the same)
  const first = polygon[0];
  const last = polygon[polygon.length - 1];
  if (first.lat !== last.lat || first.lng !== last.lng) {
    return { 
      isValid: false, 
      error: 'Polygon must be closed (first and last points must be the same).' 
    };
  }
  
  return { isValid: true };
};

/**
 * Validate temperature value
 */
export const validateTemperature = (temperature: number, unit: 'celsius' | 'fahrenheit' = 'celsius'): ValidationResult => {
  if (unit === 'celsius') {
    if (temperature < -100 || temperature > 60) {
      return { 
        isValid: false, 
        error: `Temperature ${temperature}°C is outside reasonable range (-100 to 60°C).` 
      };
    }
  } else if (unit === 'fahrenheit') {
    if (temperature < -148 || temperature > 140) {
      return { 
        isValid: false, 
        error: `Temperature ${temperature}°F is outside reasonable range (-148 to 140°F).` 
      };
    }
  }
  
  return { isValid: true };
};

/**
 * Validate precipitation value
 */
export const validatePrecipitation = (precipitation: number): ValidationResult => {
  if (precipitation < 0) {
    return { isValid: false, error: 'Precipitation cannot be negative.' };
  }
  
  if (precipitation > 1000) {
    return { 
      isValid: false, 
      error: `Precipitation ${precipitation}mm exceeds maximum reasonable value.` 
    };
  }
  
  return { isValid: true };
};

/**
 * Validate wind speed value
 */
export const validateWindSpeed = (windSpeed: number): ValidationResult => {
  if (windSpeed < 0) {
    return { isValid: false, error: 'Wind speed cannot be negative.' };
  }
  
  if (windSpeed > 200) {
    return { 
      isValid: false, 
      error: `Wind speed ${windSpeed} m/s exceeds maximum possible value.` 
    };
  }
  
  return { isValid: true };
};

/**
 * Validate Air Quality Index
 */
export const validateAQI = (aqi: number): ValidationResult => {
  if (aqi < 0 || aqi > 500) {
    return { isValid: false, error: `AQI ${aqi} is outside valid range (0-500).` };
  }
  
  return { isValid: true };
};

/**
 * Validate probability value (0-1 range)
 */
export const validateProbability = (probability: number): ValidationResult => {
  if (probability < 0 || probability > 1) {
    return { 
      isValid: false, 
      error: `Probability ${probability} must be between 0 and 1.` 
    };
  }
  
  return { isValid: true };
};

/**
 * Validate user query for chat interface
 */
export const validateUserQuery = (query: string): ValidationResult => {
  if (!query || !query.trim()) {
    return { isValid: false, error: 'Query cannot be empty.' };
  }
  
  if (query.length > 1000) {
    return { isValid: false, error: 'Query exceeds maximum length of 1000 characters.' };
  }
  
  // Check for potentially harmful content (basic filtering)
  const harmfulPatterns = [
    /<script.*?>.*?<\/script>/gi,
    /javascript:/gi,
    /on\w+\s*=/gi,
  ];
  
  for (const pattern of harmfulPatterns) {
    if (pattern.test(query)) {
      return { isValid: false, error: 'Query contains potentially harmful content.' };
    }
  }
  
  return { isValid: true };
};

/**
 * Validate location name
 */
export const validateLocationName = (name: string): ValidationResult => {
  if (!name || !name.trim()) {
    return { isValid: false, error: 'Location name cannot be empty.' };
  }
  
  if (name.length > 200) {
    return { isValid: false, error: 'Location name exceeds maximum length of 200 characters.' };
  }
  
  // Allow letters, numbers, spaces, and common punctuation
  const validNamePattern = /^[a-zA-Z0-9\s\-\.,\']+$/;
  if (!validNamePattern.test(name)) {
    return { isValid: false, error: 'Location name contains invalid characters.' };
  }
  
  return { isValid: true };
};

/**
 * Sanitize user input by removing potentially harmful content
 */
export const sanitizeInput = (input: string): string => {
  if (!input) return '';
  
  // Remove HTML tags
  let sanitized = input.replace(/<[^>]+>/g, '');
  
  // Remove script tags and javascript
  sanitized = sanitized.replace(/<script.*?>.*?<\/script>/gi, '');
  sanitized = sanitized.replace(/javascript:/gi, '');
  
  // Remove event handlers
  sanitized = sanitized.replace(/on\w+\s*=\s*["'][^"']*["']/gi, '');
  
  return sanitized.trim();
};

/**
 * Validate data quality and return warnings for missing or suspicious values
 */
export const validateDataQuality = (dataPoints: WeatherDataPoint[]): ValidationResult => {
  if (!dataPoints || dataPoints.length === 0) {
    return { isValid: false, error: 'No data points provided.' };
  }
  
  const warnings: string[] = [];
  let missingCount = 0;
  const missingFields = new Set<string>();
  
  for (let i = 0; i < dataPoints.length; i++) {
    const point = dataPoints[i];
    
    if (!point.timestamp) {
      return { 
        isValid: false, 
        error: `Missing timestamp in data point ${i + 1}.` 
      };
    }
    
    // Count missing values
    const fields = ['temperature', 'precipitation', 'windSpeed', 'airQualityIndex'];
    let pointMissingCount = 0;
    
    for (const field of fields) {
      if (!(field in point) || point[field as keyof WeatherDataPoint] == null) {
        missingFields.add(field);
        pointMissingCount++;
      }
    }
    
    if (pointMissingCount > 0) {
      missingCount++;
    }
  }
  
  // Add warnings for missing data
  if (missingFields.size > 0) {
    warnings.push(`Missing data detected in fields: ${Array.from(missingFields).join(', ')}`);
  }
  
  // Warn if too much data is missing
  const missingPercentage = (missingCount / dataPoints.length) * 100;
  if (missingPercentage > 50) {
    warnings.push(`High percentage of missing data: ${missingPercentage.toFixed(1)}%`);
  }
  
  return { isValid: true, warnings };
};

/**
 * Validate location info object
 */
export const validateLocationInfo = (location: LocationInfo): ValidationResult => {
  const coordValidation = validateCoordinates(location.latitude, location.longitude);
  if (!coordValidation.isValid) {
    return coordValidation;
  }
  
  if (location.name) {
    const nameValidation = validateLocationName(location.name);
    if (!nameValidation.isValid) {
      return nameValidation;
    }
  }
  
  if (location.regionPolygon) {
    const polygonValidation = validatePolygon(location.regionPolygon);
    if (!polygonValidation.isValid) {
      return polygonValidation;
    }
  }
  
  return { isValid: true };
};