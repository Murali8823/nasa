// Core data types for the NASA Earth Dashboard

export interface LatLng {
  lat: number;
  lng: number;
}

export interface LocationInfo {
  latitude: number;
  longitude: number;
  name?: string;
  country?: string;
  regionPolygon?: LatLng[];
}

export interface WeatherDataPoint {
  timestamp: Date;
  temperature?: number;
  precipitation?: number;
  windSpeed?: number;
  airQualityIndex?: number;
}

export interface TimeSeriesData {
  data: WeatherDataPoint[];
  unit: string;
  parameter: string;
}

export interface ProbabilityMetrics {
  highTemperatureProb: number; // >90°F (0-1)
  heavyRainProb: number;       // >50mm/day (0-1)
  poorAirQualityProb: number;  // AQI >100 (0-1)
  highWindProb: number;        // >25mph (0-1)
}

export interface WeatherData {
  temperature: TimeSeriesData;
  precipitation: TimeSeriesData;
  windSpeed: TimeSeriesData;
  airQuality: TimeSeriesData;
  probabilities: ProbabilityMetrics;
}

export interface DateRange {
  startDate: Date;
  endDate: Date;
}

export interface ChatMessage {
  id: string;
  content: string;
  sender: 'user' | 'assistant';
  timestamp: Date;
  context?: WeatherData;
}

export interface UserProfile {
  userId: string;
  savedLocations: LocationInfo[];
  queryHistory: QueryRecord[];
  preferences: UserPreferences;
}

export interface QueryRecord {
  id: string;
  location: LocationInfo;
  dateRange: DateRange;
  timestamp: Date;
  parameters: string[];
}

export interface UserPreferences {
  temperatureUnit: 'celsius' | 'fahrenheit';
  theme: 'light' | 'dark';
  defaultMapView: LatLng;
}

// API Request/Response Types
export interface WeatherDataRequest {
  latitude: number;
  longitude: number;
  startDate: Date;
  endDate: Date;
  parameters: string[];
}

export interface WeatherAPIResponse {
  location: LocationInfo;
  weatherData: WeatherData;
  metadata: Record<string, any>;
  success: boolean;
}

export interface GeminiChatRequest {
  query: string;
  context?: WeatherData;
  conversationHistory?: Array<{ role: string; content: string }>;
}

export interface GeminiChatResponse {
  message: string;
  confidence: number;
  sources: string[];
  suggestions: string[];
  success: boolean;
}

export interface ErrorResponse {
  errorCode: string;
  message: string;
  details?: Record<string, any>;
  retryAfter?: number;
  suggestions: string[];
}

export interface DataExportRequest {
  location: LocationInfo;
  dateRange: DateRange;
  parameters: string[];
  format: 'csv' | 'json';
}

export interface DataExportResponse {
  downloadUrl: string;
  fileSize: number;
  expiresAt: Date;
  format: string;
}

// Validation Types
export interface ValidationResult {
  isValid: boolean;
  error?: string;
  warnings?: string[];
}

export interface ValidationError {
  field: string;
  message: string;
  value: any;
}

// Component Props Types
export interface MapPickerProps {
  onLocationSelect: (coordinates: LatLng) => void;
  onRegionSelect: (polygon: LatLng[]) => void;
  onAreaSelect?: (bounds: [number, number, number, number]) => void;
  initialLocation?: LatLng;
  selectedArea?: [number, number, number, number] | null;
  selectedPolygon?: LatLng[] | null;
  isDrawingMode?: boolean;
  className?: string;
}

export interface WeatherDashboardProps {
  data: WeatherData;
  location: LocationInfo;
  dateRange: DateRange;
  loading?: boolean;
  error?: string;
}

export interface GeminiChatProps {
  weatherContext?: WeatherData;
  onMessageSend: (message: string) => void;
  messages: ChatMessage[];
  loading?: boolean;
  error?: string;
}

export interface ProbabilityGraphProps {
  probabilities: ProbabilityMetrics;
  parameter: string;
  threshold: number;
  className?: string;
}

export interface DataExportButtonProps {
  data: WeatherData;
  location: LocationInfo;
  dateRange: DateRange;
  onExport: (request: DataExportRequest) => void;
  loading?: boolean;
}