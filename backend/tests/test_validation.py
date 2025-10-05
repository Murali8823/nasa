import pytest
from datetime import datetime, timedelta
from app.utils.validation import (
    validate_coordinates, validate_date_range, validate_weather_parameters,
    validate_polygon_coordinates, validate_temperature_value, validate_precipitation_value,
    validate_wind_speed_value, validate_air_quality_index, validate_probability_value,
    validate_user_query, validate_location_name, sanitize_input, validate_data_quality
)


class TestValidateCoordinates:
    def test_valid_coordinates(self):
        assert validate_coordinates(40.7128, -74.0060) == True

    def test_invalid_latitude_too_high(self):
        assert validate_coordinates(91.0, -74.0060) == False

    def test_invalid_latitude_too_low(self):
        assert validate_coordinates(-91.0, -74.0060) == False

    def test_invalid_longitude_too_high(self):
        assert validate_coordinates(40.7128, 181.0) == False

    def test_invalid_longitude_too_low(self):
        assert validate_coordinates(40.7128, -181.0) == False

    def test_boundary_coordinates(self):
        assert validate_coordinates(90.0, 180.0) == True
        assert validate_coordinates(-90.0, -180.0) == True


class TestValidateDateRange:
    def test_valid_date_range(self):
        start = datetime.now() - timedelta(days=7)
        end = datetime.now() - timedelta(days=1)
        is_valid, error = validate_date_range(start, end)
        assert is_valid == True
        assert error is None

    def test_invalid_start_after_end(self):
        start = datetime.now() - timedelta(days=1)
        end = datetime.now() - timedelta(days=7)
        is_valid, error = validate_date_range(start, end)
        assert is_valid == False
        assert "Start date must be before end date" in error

    def test_invalid_future_start_date(self):
        start = datetime.now() + timedelta(days=1)
        end = datetime.now() + timedelta(days=7)
        is_valid, error = validate_date_range(start, end)
        assert is_valid == False
        assert "Start date cannot be in the future" in error

    def test_invalid_date_range_too_large(self):
        start = datetime.now() - timedelta(days=4000)
        end = datetime.now()
        is_valid, error = validate_date_range(start, end)
        assert is_valid == False
        assert "Date range cannot exceed 10 years" in error


class TestValidateWeatherParameters:
    def test_valid_parameters(self):
        params = ["temperature", "precipitation", "wind_speed"]
        is_valid, error = validate_weather_parameters(params)
        assert is_valid == True
        assert error is None

    def test_invalid_parameters(self):
        params = ["temperature", "invalid_param"]
        is_valid, error = validate_weather_parameters(params)
        assert is_valid == False
        assert "Invalid parameters: invalid_param" in error

    def test_empty_parameters(self):
        params = []
        is_valid, error = validate_weather_parameters(params)
        assert is_valid == True  # Empty list is allowed in this function


class TestValidatePolygonCoordinates:
    def test_valid_polygon(self):
        polygon = [(40.0, -74.0), (41.0, -74.0), (41.0, -73.0), (40.0, -74.0)]
        is_valid, error = validate_polygon_coordinates(polygon)
        assert is_valid == True
        assert error is None

    def test_invalid_polygon_too_few_points(self):
        polygon = [(40.0, -74.0), (41.0, -74.0)]
        is_valid, error = validate_polygon_coordinates(polygon)
        assert is_valid == False
        assert "Polygon must have at least 3 points" in error

    def test_invalid_polygon_coordinates(self):
        polygon = [(91.0, -74.0), (41.0, -74.0), (41.0, -73.0), (91.0, -74.0)]
        is_valid, error = validate_polygon_coordinates(polygon)
        assert is_valid == False
        assert "Invalid coordinates" in error

    def test_invalid_polygon_not_closed(self):
        polygon = [(40.0, -74.0), (41.0, -74.0), (41.0, -73.0), (40.0, -73.0)]
        is_valid, error = validate_polygon_coordinates(polygon)
        assert is_valid == False
        assert "Polygon must be closed" in error


class TestValidateTemperatureValue:
    def test_valid_celsius_temperature(self):
        is_valid, error = validate_temperature_value(25.0, "celsius")
        assert is_valid == True
        assert error is None

    def test_valid_fahrenheit_temperature(self):
        is_valid, error = validate_temperature_value(77.0, "fahrenheit")
        assert is_valid == True
        assert error is None

    def test_invalid_celsius_too_high(self):
        is_valid, error = validate_temperature_value(70.0, "celsius")
        assert is_valid == False
        assert "outside reasonable range" in error

    def test_invalid_fahrenheit_too_high(self):
        is_valid, error = validate_temperature_value(150.0, "fahrenheit")
        assert is_valid == False
        assert "outside reasonable range" in error

    def test_invalid_unit(self):
        is_valid, error = validate_temperature_value(25.0, "kelvin")
        assert is_valid == False
        assert "Invalid temperature unit" in error


class TestValidatePrecipitationValue:
    def test_valid_precipitation(self):
        is_valid, error = validate_precipitation_value(25.5)
        assert is_valid == True
        assert error is None

    def test_invalid_negative_precipitation(self):
        is_valid, error = validate_precipitation_value(-5.0)
        assert is_valid == False
        assert "Precipitation cannot be negative" in error

    def test_invalid_excessive_precipitation(self):
        is_valid, error = validate_precipitation_value(1500.0)
        assert is_valid == False
        assert "exceeds maximum reasonable value" in error


class TestValidateWindSpeedValue:
    def test_valid_wind_speed(self):
        is_valid, error = validate_wind_speed_value(15.5)
        assert is_valid == True
        assert error is None

    def test_invalid_negative_wind_speed(self):
        is_valid, error = validate_wind_speed_value(-5.0)
        assert is_valid == False
        assert "Wind speed cannot be negative" in error

    def test_invalid_excessive_wind_speed(self):
        is_valid, error = validate_wind_speed_value(250.0)
        assert is_valid == False
        assert "exceeds maximum possible value" in error


class TestValidateAirQualityIndex:
    def test_valid_aqi(self):
        is_valid, error = validate_air_quality_index(150)
        assert is_valid == True
        assert error is None

    def test_invalid_aqi_too_low(self):
        is_valid, error = validate_air_quality_index(-10)
        assert is_valid == False
        assert "outside valid range" in error

    def test_invalid_aqi_too_high(self):
        is_valid, error = validate_air_quality_index(600)
        assert is_valid == False
        assert "outside valid range" in error


class TestValidateProbabilityValue:
    def test_valid_probability(self):
        is_valid, error = validate_probability_value(0.75)
        assert is_valid == True
        assert error is None

    def test_invalid_probability_too_low(self):
        is_valid, error = validate_probability_value(-0.1)
        assert is_valid == False
        assert "must be between 0 and 1" in error

    def test_invalid_probability_too_high(self):
        is_valid, error = validate_probability_value(1.5)
        assert is_valid == False
        assert "must be between 0 and 1" in error


class TestValidateUserQuery:
    def test_valid_query(self):
        is_valid, error = validate_user_query("What's the weather like today?")
        assert is_valid == True
        assert error is None

    def test_invalid_empty_query(self):
        is_valid, error = validate_user_query("")
        assert is_valid == False
        assert "Query cannot be empty" in error

    def test_invalid_query_too_long(self):
        long_query = "x" * 1001
        is_valid, error = validate_user_query(long_query)
        assert is_valid == False
        assert "exceeds maximum length" in error

    def test_invalid_query_with_script(self):
        malicious_query = "Hello <script>alert('xss')</script>"
        is_valid, error = validate_user_query(malicious_query)
        assert is_valid == False
        assert "potentially harmful content" in error


class TestValidateLocationName:
    def test_valid_location_name(self):
        is_valid, error = validate_location_name("New York City")
        assert is_valid == True
        assert error is None

    def test_invalid_empty_name(self):
        is_valid, error = validate_location_name("")
        assert is_valid == False
        assert "Location name cannot be empty" in error

    def test_invalid_name_too_long(self):
        long_name = "x" * 201
        is_valid, error = validate_location_name(long_name)
        assert is_valid == False
        assert "exceeds maximum length" in error

    def test_invalid_name_with_special_characters(self):
        is_valid, error = validate_location_name("New York <script>")
        assert is_valid == False
        assert "contains invalid characters" in error


class TestSanitizeInput:
    def test_sanitize_normal_input(self):
        result = sanitize_input("Hello World")
        assert result == "Hello World"

    def test_sanitize_html_tags(self):
        result = sanitize_input("Hello <b>World</b>")
        assert result == "Hello World"

    def test_sanitize_script_tags(self):
        result = sanitize_input("Hello <script>alert('xss')</script> World")
        assert result == "Hello  World"

    def test_sanitize_javascript(self):
        result = sanitize_input("Hello javascript:alert('xss') World")
        assert result == "Hello  World"

    def test_sanitize_event_handlers(self):
        result = sanitize_input('Hello onclick="alert(\'xss\')" World')
        assert result == "Hello  World"


class TestValidateDataQuality:
    def test_valid_data_quality(self):
        data_points = [
            {"timestamp": datetime.now(), "temperature": 25.0, "precipitation": 0.0},
            {"timestamp": datetime.now(), "temperature": 26.0, "precipitation": 5.0}
        ]
        is_valid, error, warnings = validate_data_quality(data_points)
        assert is_valid == True
        assert error is None

    def test_invalid_empty_data(self):
        is_valid, error, warnings = validate_data_quality([])
        assert is_valid == False
        assert "No data points provided" in error

    def test_invalid_missing_timestamp(self):
        data_points = [{"temperature": 25.0}]
        is_valid, error, warnings = validate_data_quality(data_points)
        assert is_valid == False
        assert "Missing timestamp" in error

    def test_data_quality_with_warnings(self):
        data_points = [
            {"timestamp": datetime.now(), "temperature": 25.0},  # Missing precipitation
            {"timestamp": datetime.now(), "temperature": 26.0, "precipitation": 5.0}
        ]
        is_valid, error, warnings = validate_data_quality(data_points)
        assert is_valid == True
        assert len(warnings) > 0
        assert "Missing data detected" in warnings[0]