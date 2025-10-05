import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError
from app.models.core import (
    LocationInfo, WeatherDataPoint, TimeSeriesData, ProbabilityMetrics,
    WeatherData, DateRange, ChatMessage, UserPreferences, QueryRecord, UserProfile
)


class TestLocationInfo:
    def test_valid_location(self):
        location = LocationInfo(latitude=40.7128, longitude=-74.0060, name="New York")
        assert location.latitude == 40.7128
        assert location.longitude == -74.0060
        assert location.name == "New York"

    def test_invalid_latitude(self):
        with pytest.raises(ValidationError):
            LocationInfo(latitude=91.0, longitude=-74.0060)

    def test_invalid_longitude(self):
        with pytest.raises(ValidationError):
            LocationInfo(latitude=40.7128, longitude=181.0)

    def test_valid_polygon(self):
        polygon = [(40.0, -74.0), (41.0, -74.0), (41.0, -73.0), (40.0, -73.0), (40.0, -74.0)]
        location = LocationInfo(latitude=40.5, longitude=-73.5, region_polygon=polygon)
        assert len(location.region_polygon) == 5

    def test_invalid_polygon_too_few_points(self):
        with pytest.raises(ValidationError):
            LocationInfo(latitude=40.5, longitude=-73.5, region_polygon=[(40.0, -74.0), (41.0, -74.0)])

    def test_invalid_polygon_coordinates(self):
        with pytest.raises(ValidationError):
            LocationInfo(
                latitude=40.5, 
                longitude=-73.5, 
                region_polygon=[(91.0, -74.0), (41.0, -74.0), (41.0, -73.0), (91.0, -74.0)]
            )


class TestWeatherDataPoint:
    def test_valid_weather_data_point(self):
        point = WeatherDataPoint(
            timestamp=datetime.now(),
            temperature=25.5,
            precipitation=10.2,
            wind_speed=5.5,
            air_quality_index=50
        )
        assert point.temperature == 25.5
        assert point.precipitation == 10.2

    def test_invalid_temperature(self):
        with pytest.raises(ValidationError):
            WeatherDataPoint(
                timestamp=datetime.now(),
                temperature=100.0  # Too high for Celsius
            )

    def test_negative_precipitation(self):
        with pytest.raises(ValidationError):
            WeatherDataPoint(
                timestamp=datetime.now(),
                precipitation=-5.0
            )

    def test_invalid_wind_speed(self):
        with pytest.raises(ValidationError):
            WeatherDataPoint(
                timestamp=datetime.now(),
                wind_speed=250.0  # Too high
            )

    def test_invalid_aqi(self):
        with pytest.raises(ValidationError):
            WeatherDataPoint(
                timestamp=datetime.now(),
                air_quality_index=600  # Above maximum
            )


class TestTimeSeriesData:
    def test_valid_time_series(self):
        data_points = [
            WeatherDataPoint(timestamp=datetime.now(), temperature=25.0),
            WeatherDataPoint(timestamp=datetime.now(), temperature=26.0)
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        assert len(time_series.data) == 2
        assert time_series.unit == "°C"

    def test_empty_data_points(self):
        with pytest.raises(ValidationError):
            TimeSeriesData(data=[], unit="°C", parameter="temperature")


class TestProbabilityMetrics:
    def test_valid_probabilities(self):
        probs = ProbabilityMetrics(
            high_temperature_prob=0.75,
            heavy_rain_prob=0.25,
            poor_air_quality_prob=0.10,
            high_wind_prob=0.05
        )
        assert probs.high_temperature_prob == 0.75

    def test_invalid_probability_above_one(self):
        with pytest.raises(ValidationError):
            ProbabilityMetrics(
                high_temperature_prob=1.5,
                heavy_rain_prob=0.25,
                poor_air_quality_prob=0.10,
                high_wind_prob=0.05
            )

    def test_invalid_probability_below_zero(self):
        with pytest.raises(ValidationError):
            ProbabilityMetrics(
                high_temperature_prob=0.75,
                heavy_rain_prob=-0.25,
                poor_air_quality_prob=0.10,
                high_wind_prob=0.05
            )


class TestDateRange:
    def test_valid_date_range(self):
        start = datetime.now() - timedelta(days=7)
        end = datetime.now() - timedelta(days=1)
        date_range = DateRange(start_date=start, end_date=end)
        assert date_range.start_date < date_range.end_date

    def test_invalid_date_range_end_before_start(self):
        start = datetime.now() - timedelta(days=1)
        end = datetime.now() - timedelta(days=7)
        with pytest.raises(ValidationError):
            DateRange(start_date=start, end_date=end)

    def test_invalid_future_start_date(self):
        start = datetime.now() + timedelta(days=1)
        end = datetime.now() + timedelta(days=7)
        with pytest.raises(ValidationError):
            DateRange(start_date=start, end_date=end)


class TestChatMessage:
    def test_valid_chat_message(self):
        message = ChatMessage(
            id="msg_123",
            content="What's the weather like?",
            sender="user",
            timestamp=datetime.now()
        )
        assert message.sender == "user"
        assert message.content == "What's the weather like?"

    def test_invalid_sender(self):
        with pytest.raises(ValidationError):
            ChatMessage(
                id="msg_123",
                content="Hello",
                sender="invalid_sender",
                timestamp=datetime.now()
            )

    def test_message_too_long(self):
        with pytest.raises(ValidationError):
            ChatMessage(
                id="msg_123",
                content="x" * 2001,  # Exceeds max length
                sender="user",
                timestamp=datetime.now()
            )


class TestUserPreferences:
    def test_valid_preferences(self):
        prefs = UserPreferences(
            temperature_unit="celsius",
            theme="light",
            default_map_view=(40.7128, -74.0060)
        )
        assert prefs.temperature_unit == "celsius"
        assert prefs.theme == "light"

    def test_invalid_map_view_coordinates(self):
        with pytest.raises(ValidationError):
            UserPreferences(
                temperature_unit="celsius",
                theme="light",
                default_map_view=(91.0, -74.0060)  # Invalid latitude
            )


class TestQueryRecord:
    def test_valid_query_record(self):
        location = LocationInfo(latitude=40.7128, longitude=-74.0060)
        date_range = DateRange(
            start_date=datetime.now() - timedelta(days=7),
            end_date=datetime.now() - timedelta(days=1)
        )
        query = QueryRecord(
            id="query_123",
            location=location,
            date_range=date_range,
            timestamp=datetime.now(),
            parameters=["temperature", "precipitation"]
        )
        assert len(query.parameters) == 2

    def test_invalid_parameters(self):
        location = LocationInfo(latitude=40.7128, longitude=-74.0060)
        date_range = DateRange(
            start_date=datetime.now() - timedelta(days=7),
            end_date=datetime.now() - timedelta(days=1)
        )
        with pytest.raises(ValidationError):
            QueryRecord(
                id="query_123",
                location=location,
                date_range=date_range,
                timestamp=datetime.now(),
                parameters=["invalid_parameter"]
            )


class TestUserProfile:
    def test_valid_user_profile(self):
        location = LocationInfo(latitude=40.7128, longitude=-74.0060, name="New York")
        profile = UserProfile(
            user_id="user_123",
            saved_locations=[location],
            query_history=[],
            preferences=UserPreferences()
        )
        assert profile.user_id == "user_123"
        assert len(profile.saved_locations) == 1

    def test_too_many_saved_locations(self):
        locations = [
            LocationInfo(latitude=i, longitude=i, name=f"Location {i}")
            for i in range(51)  # Exceeds limit of 50
        ]
        with pytest.raises(ValidationError):
            UserProfile(
                user_id="user_123",
                saved_locations=locations
            )