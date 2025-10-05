import pytest
import numpy as np
from datetime import datetime, date, timedelta
from unittest.mock import patch

from app.services.data_processor import (
    WeatherDataProcessor, ThresholdConfig, StatisticalSummary, 
    TrendAnalysis, ExtremeEvent
)
from app.models.core import (
    WeatherDataPoint, TimeSeriesData, WeatherData, ProbabilityMetrics
)


class TestWeatherDataProcessor:
    @pytest.fixture
    def processor(self):
        return WeatherDataProcessor()

    @pytest.fixture
    def custom_processor(self):
        config = ThresholdConfig(
            high_temperature_celsius=30.0,
            heavy_rainfall_mm=25.0,
            poor_air_quality_aqi=80,
            high_wind_speed_ms=10.0
        )
        return WeatherDataProcessor(config)

    @pytest.fixture
    def sample_temperature_data(self):
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=35.0),  # Above threshold
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=28.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=33.0),  # Above threshold
            WeatherDataPoint(timestamp=datetime(2023, 1, 5), temperature=30.0),
        ]
        return TimeSeriesData(data=data_points, unit="°C", parameter="temperature")

    @pytest.fixture
    def sample_precipitation_data(self):
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=5.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=60.0),  # Above threshold
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), precipitation=0.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 4), precipitation=75.0),  # Above threshold
            WeatherDataPoint(timestamp=datetime(2023, 1, 5), precipitation=10.0),
        ]
        return TimeSeriesData(data=data_points, unit="mm/day", parameter="precipitation")

    @pytest.fixture
    def sample_weather_data(self, sample_temperature_data, sample_precipitation_data):
        wind_data = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=5.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=15.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), wind_speed=8.0),
            ],
            unit="m/s",
            parameter="wind_speed"
        )
        
        air_quality_data = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=50),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=120),  # Above threshold
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), air_quality_index=80),
            ],
            unit="AQI",
            parameter="air_quality"
        )
        
        return WeatherData(
            temperature=sample_temperature_data,
            precipitation=sample_precipitation_data,
            wind_speed=wind_data,
            air_quality=air_quality_data,
            probabilities=ProbabilityMetrics(0.0, 0.0, 0.0, 0.0)  # Will be recalculated
        )

    def test_extract_values_success(self, processor, sample_temperature_data):
        values = processor._extract_values(sample_temperature_data, 'temperature')
        
        assert len(values) == 5
        assert values == [25.0, 35.0, 28.0, 33.0, 30.0]

    def test_extract_values_with_none_values(self, processor):
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=None),
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=28.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        values = processor._extract_values(time_series, 'temperature')
        
        assert len(values) == 2
        assert values == [25.0, 28.0]

    def test_calculate_threshold_probability_greater(self, processor):
        values = [20.0, 35.0, 25.0, 40.0, 30.0]  # 2 out of 5 above 32.2
        
        prob = processor._calculate_threshold_probability(values, 32.2, 'greater')
        
        assert prob == 0.4  # 2/5

    def test_calculate_threshold_probability_empty_values(self, processor):
        prob = processor._calculate_threshold_probability([], 32.2, 'greater')
        assert prob == 0.0

    def test_calculate_probabilities_success(self, processor, sample_weather_data):
        probabilities = processor.calculate_probabilities(sample_weather_data)
        
        assert isinstance(probabilities, ProbabilityMetrics)
        assert probabilities.high_temperature_prob == 0.4  # 2 out of 5 above 32.2°C
        assert probabilities.heavy_rain_prob == 0.4  # 2 out of 5 above 50mm
        assert probabilities.poor_air_quality_prob == 1/3  # 1 out of 3 above 100 AQI
        assert probabilities.high_wind_prob == 0.0  # None above 11.18 m/s

    def test_calculate_probabilities_with_custom_thresholds(self, custom_processor, sample_weather_data):
        probabilities = custom_processor.calculate_probabilities(sample_weather_data)
        
        # With lower thresholds, more values should exceed them
        assert probabilities.high_temperature_prob == 0.6  # 3 out of 5 above 30°C
        assert probabilities.heavy_rain_prob == 0.4  # 2 out of 5 above 25mm

    def test_calculate_statistical_summary_success(self, processor, sample_temperature_data):
        summary = processor.calculate_statistical_summary(sample_temperature_data, 'temperature')
        
        assert isinstance(summary, StatisticalSummary)
        assert summary.mean == 30.2  # (25+35+28+33+30)/5
        assert summary.median == 30.0
        assert summary.min == 25.0
        assert summary.max == 35.0
        assert summary.count == 5
        assert summary.std > 0

    def test_calculate_statistical_summary_empty_data(self, processor):
        empty_data = TimeSeriesData(data=[], unit="°C", parameter="temperature")
        summary = processor.calculate_statistical_summary(empty_data, 'temperature')
        
        assert summary.count == 0
        assert summary.mean == 0.0

    def test_detect_extreme_events_heatwave(self, processor):
        # Create data with a 4-day heatwave
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=30.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=35.0),  # Start heatwave
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=36.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=34.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 5), temperature=33.0),  # End heatwave
            WeatherDataPoint(timestamp=datetime(2023, 1, 6), temperature=28.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        events = processor.detect_extreme_events(time_series, 'temperature', 'heatwave')
        
        assert len(events) == 1
        event = events[0]
        assert event.event_type == "heatwave"
        assert event.start_date == date(2023, 1, 2)
        assert event.end_date == date(2023, 1, 5)
        assert event.duration_days == 4
        assert event.peak_value == 36.0

    def test_detect_extreme_events_drought(self, processor):
        # Create data with drought period (low precipitation for 30+ days)
        data_points = []
        for i in range(35):  # 35 days of low precipitation
            data_points.append(WeatherDataPoint(
                timestamp=datetime(2023, 1, 1) + timedelta(days=i),
                precipitation=0.5  # Below 1.0 mm/day threshold
            ))
        
        time_series = TimeSeriesData(data=data_points, unit="mm/day", parameter="precipitation")
        
        events = processor.detect_extreme_events(time_series, 'precipitation', 'drought')
        
        assert len(events) == 1
        event = events[0]
        assert event.event_type == "drought"
        assert event.duration_days == 35

    def test_detect_extreme_events_no_events(self, processor, sample_temperature_data):
        # No sustained periods above threshold
        events = processor.detect_extreme_events(sample_temperature_data, 'temperature', 'heatwave')
        assert len(events) == 0

    def test_determine_severity_heatwave(self, processor):
        assert processor._determine_severity(35.0, "heatwave") == "moderate"
        assert processor._determine_severity(38.0, "heatwave") == "severe"
        assert processor._determine_severity(42.0, "heatwave") == "extreme"

    def test_determine_severity_heavy_rain(self, processor):
        assert processor._determine_severity(60.0, "heavy_rain") == "moderate"
        assert processor._determine_severity(80.0, "heavy_rain") == "severe"
        assert processor._determine_severity(120.0, "heavy_rain") == "extreme"

    def test_analyze_trends_increasing(self, processor):
        # Create data with increasing trend
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=20.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=22.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=24.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=26.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 5), temperature=28.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        trend = processor.analyze_trends(time_series, 'temperature')
        
        assert isinstance(trend, TrendAnalysis)
        assert trend.slope > 0
        assert trend.trend_direction == "increasing"
        assert trend.confidence_level > 90  # Strong trend

    def test_analyze_trends_stable(self, processor):
        # Create data with no clear trend
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=24.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=26.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=25.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 5), temperature=25.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        trend = processor.analyze_trends(time_series, 'temperature')
        
        assert trend.trend_direction == "stable"
        assert trend.confidence_level == 0.0

    def test_analyze_trends_insufficient_data(self, processor):
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
            WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=26.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        trend = processor.analyze_trends(time_series, 'temperature')
        
        assert trend.trend_direction == "stable"
        assert trend.slope == 0.0

    def test_smooth_time_series_savgol(self, processor, sample_temperature_data):
        smoothed = processor.smooth_time_series(sample_temperature_data, 'temperature', window_size=3, method="savgol")
        
        assert isinstance(smoothed, TimeSeriesData)
        assert len(smoothed.data) == len(sample_temperature_data.data)
        # Values should be smoothed (different from original)
        original_values = processor._extract_values(sample_temperature_data, 'temperature')
        smoothed_values = processor._extract_values(smoothed, 'temperature')
        assert smoothed_values != original_values

    def test_smooth_time_series_rolling(self, processor, sample_temperature_data):
        smoothed = processor.smooth_time_series(sample_temperature_data, 'temperature', window_size=3, method="rolling")
        
        assert isinstance(smoothed, TimeSeriesData)
        assert len(smoothed.data) == len(sample_temperature_data.data)

    def test_smooth_time_series_insufficient_data(self, processor):
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        smoothed = processor.smooth_time_series(time_series, 'temperature', window_size=5)
        
        # Should return original data unchanged
        assert smoothed == time_series

    def test_simple_moving_average(self, processor):
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        smoothed = processor._simple_moving_average(values, 3)
        
        assert len(smoothed) == 5
        # Middle value should be average of surrounding values
        assert smoothed[2] == 3.0  # Average of [2, 3, 4]

    def test_calculate_heat_index(self, processor):
        # Test normal conditions
        heat_index = processor.calculate_heat_index(30.0, 70.0)
        assert heat_index > 30.0  # Should be higher than actual temperature
        
        # Test low temperature (heat index not applicable)
        heat_index_low = processor.calculate_heat_index(20.0, 70.0)
        assert heat_index_low == 20.0  # Should return original temperature

    def test_calculate_wind_chill(self, processor):
        # Test cold and windy conditions
        wind_chill = processor.calculate_wind_chill(-10.0, 10.0)
        assert wind_chill < -10.0  # Should be colder than actual temperature
        
        # Test warm conditions (wind chill not applicable)
        wind_chill_warm = processor.calculate_wind_chill(20.0, 10.0)
        assert wind_chill_warm == 20.0  # Should return original temperature

    def test_aggregate_temporal_data_daily_mean(self, processor):
        # Create hourly data for aggregation
        data_points = []
        for hour in range(24):
            data_points.append(WeatherDataPoint(
                timestamp=datetime(2023, 1, 1, hour),
                temperature=20.0 + hour  # Increasing temperature
            ))
        
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        aggregated = processor.aggregate_temporal_data(time_series, 'temperature', 'daily', 'mean')
        
        assert len(aggregated.data) == 1  # Should have 1 daily value
        assert aggregated.data[0].temperature == 31.5  # Mean of 20-43

    def test_aggregate_temporal_data_weekly_max(self, processor):
        # Create daily data for a week
        data_points = []
        for day in range(7):
            data_points.append(WeatherDataPoint(
                timestamp=datetime(2023, 1, 1) + timedelta(days=day),
                temperature=20.0 + day
            ))
        
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        aggregated = processor.aggregate_temporal_data(time_series, 'temperature', 'weekly', 'max')
        
        assert len(aggregated.data) == 1
        assert aggregated.data[0].temperature == 26.0  # Max value

    def test_validate_data_quality_good(self, processor, sample_weather_data):
        quality_report = processor.validate_data_quality(sample_weather_data)
        
        assert quality_report["overall_quality"] in ["good", "fair"]
        assert isinstance(quality_report["issues"], list)
        assert isinstance(quality_report["statistics"], dict)
        assert isinstance(quality_report["recommendations"], list)

    def test_validate_data_quality_poor(self, processor):
        # Create weather data with mostly missing values
        temp_data = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=None),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=None),
                WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=None),
                WeatherDataPoint(timestamp=datetime(2023, 1, 5), temperature=None),
            ],
            unit="°C",
            parameter="temperature"
        )
        
        weather_data = WeatherData(
            temperature=temp_data,
            precipitation=TimeSeriesData(data=[], unit="mm", parameter="precipitation"),
            wind_speed=TimeSeriesData(data=[], unit="m/s", parameter="wind_speed"),
            air_quality=TimeSeriesData(data=[], unit="AQI", parameter="air_quality"),
            probabilities=ProbabilityMetrics(0.0, 0.0, 0.0, 0.0)
        )
        
        quality_report = processor.validate_data_quality(weather_data)
        
        assert quality_report["overall_quality"] == "poor"
        assert len(quality_report["issues"]) > 0
        assert "Low data completeness" in str(quality_report["issues"])

    def test_apply_seasonal_adjustment(self, processor):
        values = [20.0, 25.0, 30.0, 35.0, 40.0]
        base_prob = 0.5
        
        adjusted_prob = processor._apply_seasonal_adjustment(base_prob, values)
        
        # Should be slightly different from base probability
        assert adjusted_prob != base_prob
        assert 0.0 <= adjusted_prob <= 1.0

    def test_apply_seasonal_adjustment_insufficient_data(self, processor):
        values = [20.0]  # Too few values
        base_prob = 0.5
        
        adjusted_prob = processor._apply_seasonal_adjustment(base_prob, values)
        
        # Should return original probability
        assert adjusted_prob == base_prob

    def test_threshold_config_custom(self):
        config = ThresholdConfig(
            high_temperature_celsius=35.0,
            heavy_rainfall_mm=75.0
        )
        
        assert config.high_temperature_celsius == 35.0
        assert config.heavy_rainfall_mm == 75.0
        assert config.poor_air_quality_aqi == 100  # Default value

    def test_processor_with_error_handling(self, processor):
        # Test with invalid data that might cause errors
        invalid_data = WeatherData(
            temperature=TimeSeriesData(data=[], unit="°C", parameter="temperature"),
            precipitation=TimeSeriesData(data=[], unit="mm", parameter="precipitation"),
            wind_speed=TimeSeriesData(data=[], unit="m/s", parameter="wind_speed"),
            air_quality=TimeSeriesData(data=[], unit="AQI", parameter="air_quality"),
            probabilities=ProbabilityMetrics(0.0, 0.0, 0.0, 0.0)
        )
        
        # Should not raise exceptions
        probabilities = processor.calculate_probabilities(invalid_data)
        assert isinstance(probabilities, ProbabilityMetrics)
        
        quality_report = processor.validate_data_quality(invalid_data)
        assert isinstance(quality_report, dict)