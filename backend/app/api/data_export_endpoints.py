from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import List, Optional
from datetime import datetime, date
import logging
import io
import csv
import json
import zipfile
from uuid import uuid4

from ..services.nasa_data_aggregator import NASADataAggregator
from ..services.data_processor import WeatherDataProcessor
from ..models.api_models import DataExportRequest, DataExportResponse
from ..models.core import LocationInfo, DateRange

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/export", tags=["data-export"])

# Global services
nasa_data_aggregator: Optional[NASADataAggregator] = None
data_processor: Optional[WeatherDataProcessor] = None

# In-memory storage for export jobs (in production, use Redis or database)
export_jobs = {}


def get_nasa_aggregator():
    """Dependency to get NASA data aggregator"""
    if nasa_data_aggregator is None:
        raise HTTPException(status_code=503, detail="NASA data services not available")
    return nasa_data_aggregator


def get_data_processor():
    """Dependency to get data processor"""
    global data_processor
    if data_processor is None:
        data_processor = WeatherDataProcessor()
    return data_processor


@router.post("/weather-data")
async def export_weather_data(
    background_tasks: BackgroundTasks,
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameters: str = Query(default="temperature,precipitation,wind_speed,air_quality"),
    format: str = Query(default="csv", regex="^(csv|json|xlsx)$"),
    include_statistics: bool = Query(default=False),
    include_probabilities: bool = Query(default=True),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Export weather data in various formats
    """
    try:
        # Parse and validate inputs
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        param_list = [p.strip() for p in parameters.split(",")]
        
        if start >= end:
            raise HTTPException(status_code=400, detail="Start date must be before end date")
        
        # Create export job
        job_id = str(uuid4())
        export_jobs[job_id] = {
            "status": "processing",
            "created_at": datetime.now(),
            "progress": 0
        }
        
        # Start background task
        background_tasks.add_task(
            process_export_job,
            job_id, lat, lon, start, end, param_list, format,
            include_statistics, include_probabilities, aggregator, processor
        )
        
        return {
            "job_id": job_id,
            "status": "processing",
            "message": "Export job started. Use the job_id to check status and download when ready.",
            "check_status_url": f"/api/export/status/{job_id}",
            "estimated_time": "30-60 seconds"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        logger.error(f"Error starting export job: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start export: {str(e)}")


async def process_export_job(
    job_id: str,
    lat: float,
    lon: float,
    start: date,
    end: date,
    parameters: List[str],
    format: str,
    include_statistics: bool,
    include_probabilities: bool,
    aggregator: NASADataAggregator,
    processor: WeatherDataProcessor
):
    """Background task to process export job"""
    try:
        # Update progress
        export_jobs[job_id]["progress"] = 10
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, parameters
            )
        
        export_jobs[job_id]["progress"] = 50
        
        # Calculate probabilities if requested
        if include_probabilities:
            probabilities = processor.calculate_probabilities(weather_data)
            weather_data.probabilities = probabilities
        
        export_jobs[job_id]["progress"] = 70
        
        # Generate export data
        if format == "csv":
            export_data = generate_csv_export(weather_data, include_statistics, include_probabilities, processor)
            content_type = "text/csv"
            filename = f"weather_data_{lat}_{lon}_{start}_{end}.csv"
        elif format == "json":
            export_data = generate_json_export(weather_data, include_statistics, include_probabilities, processor)
            content_type = "application/json"
            filename = f"weather_data_{lat}_{lon}_{start}_{end}.json"
        elif format == "xlsx":
            export_data = generate_excel_export(weather_data, include_statistics, include_probabilities, processor)
            content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = f"weather_data_{lat}_{lon}_{start}_{end}.xlsx"
        
        export_jobs[job_id]["progress"] = 100
        export_jobs[job_id]["status"] = "completed"
        export_jobs[job_id]["data"] = export_data
        export_jobs[job_id]["content_type"] = content_type
        export_jobs[job_id]["filename"] = filename
        export_jobs[job_id]["file_size"] = len(export_data)
        
    except Exception as e:
        logger.error(f"Error processing export job {job_id}: {e}")
        export_jobs[job_id]["status"] = "failed"
        export_jobs[job_id]["error"] = str(e)


@router.get("/status/{job_id}")
async def get_export_status(job_id: str):
    """Get the status of an export job"""
    if job_id not in export_jobs:
        raise HTTPException(status_code=404, detail="Export job not found")
    
    job = export_jobs[job_id]
    
    response = {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "created_at": job["created_at"].isoformat()
    }
    
    if job["status"] == "completed":
        response["download_url"] = f"/api/export/download/{job_id}"
        response["file_size"] = job["file_size"]
        response["filename"] = job["filename"]
    elif job["status"] == "failed":
        response["error"] = job.get("error", "Unknown error")
    
    return response


@router.get("/download/{job_id}")
async def download_export(job_id: str):
    """Download the exported data"""
    if job_id not in export_jobs:
        raise HTTPException(status_code=404, detail="Export job not found")
    
    job = export_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Export job not completed")
    
    # Create streaming response
    def generate():
        yield job["data"]
    
    return StreamingResponse(
        io.BytesIO(job["data"]),
        media_type=job["content_type"],
        headers={"Content-Disposition": f"attachment; filename={job['filename']}"}
    )


@router.post("/batch")
async def batch_export_weather_data(
    background_tasks: BackgroundTasks,
    locations: str = Query(..., description="Comma-separated lat,lon pairs (e.g., '40.7,-74.0;51.5,-0.1')"),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameters: str = Query(default="temperature,precipitation"),
    format: str = Query(default="zip", regex="^(zip|json)$"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Export weather data for multiple locations
    """
    try:
        # Parse locations
        location_pairs = []
        for loc_str in locations.split(";"):
            lat_str, lon_str = loc_str.split(",")
            lat, lon = float(lat_str.strip()), float(lon_str.strip())
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError(f"Invalid coordinates: {lat}, {lon}")
            location_pairs.append((lat, lon))
        
        if len(location_pairs) > 10:  # Limit batch size
            raise HTTPException(status_code=400, detail="Maximum 10 locations per batch")
        
        # Parse dates and parameters
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        param_list = [p.strip() for p in parameters.split(",")]
        
        # Create batch job
        job_id = str(uuid4())
        export_jobs[job_id] = {
            "status": "processing",
            "created_at": datetime.now(),
            "progress": 0,
            "total_locations": len(location_pairs)
        }
        
        # Start background task
        background_tasks.add_task(
            process_batch_export_job,
            job_id, location_pairs, start, end, param_list, format, aggregator, processor
        )
        
        return {
            "job_id": job_id,
            "status": "processing",
            "locations_count": len(location_pairs),
            "message": "Batch export job started.",
            "check_status_url": f"/api/export/status/{job_id}",
            "estimated_time": f"{len(location_pairs) * 30}-{len(location_pairs) * 60} seconds"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error starting batch export: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start batch export: {str(e)}")


async def process_batch_export_job(
    job_id: str,
    locations: List[tuple],
    start: date,
    end: date,
    parameters: List[str],
    format: str,
    aggregator: NASADataAggregator,
    processor: WeatherDataProcessor
):
    """Background task to process batch export job"""
    try:
        all_data = {}
        total_locations = len(locations)
        
        async with aggregator:
            for i, (lat, lon) in enumerate(locations):
                try:
                    # Get weather data for this location
                    weather_data = await aggregator.get_comprehensive_weather_data(
                        lat, lon, start, end, parameters
                    )
                    
                    # Calculate probabilities
                    probabilities = processor.calculate_probabilities(weather_data)
                    weather_data.probabilities = probabilities
                    
                    # Store data
                    location_key = f"{lat}_{lon}"
                    all_data[location_key] = {
                        "location": {"latitude": lat, "longitude": lon},
                        "weather_data": weather_data
                    }
                    
                    # Update progress
                    progress = int((i + 1) / total_locations * 90)
                    export_jobs[job_id]["progress"] = progress
                    
                except Exception as e:
                    logger.error(f"Error processing location {lat}, {lon}: {e}")
                    all_data[f"{lat}_{lon}"] = {"error": str(e)}
        
        # Generate export
        if format == "zip":
            export_data = generate_batch_zip_export(all_data, start, end)
            content_type = "application/zip"
            filename = f"batch_weather_data_{start}_{end}.zip"
        else:  # json
            export_data = generate_batch_json_export(all_data, start, end)
            content_type = "application/json"
            filename = f"batch_weather_data_{start}_{end}.json"
        
        export_jobs[job_id]["progress"] = 100
        export_jobs[job_id]["status"] = "completed"
        export_jobs[job_id]["data"] = export_data
        export_jobs[job_id]["content_type"] = content_type
        export_jobs[job_id]["filename"] = filename
        export_jobs[job_id]["file_size"] = len(export_data)
        
    except Exception as e:
        logger.error(f"Error processing batch export job {job_id}: {e}")
        export_jobs[job_id]["status"] = "failed"
        export_jobs[job_id]["error"] = str(e)


def generate_csv_export(weather_data, include_statistics, include_probabilities, processor):
    """Generate CSV export data"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    header = ["timestamp", "temperature", "precipitation", "wind_speed", "air_quality_index"]
    writer.writerow(header)
    
    # Combine all data points by timestamp
    all_timestamps = set()
    for ts in [weather_data.temperature, weather_data.precipitation, weather_data.wind_speed, weather_data.air_quality]:
        for point in ts.data:
            all_timestamps.add(point.timestamp)
    
    # Write data rows
    for timestamp in sorted(all_timestamps):
        row = [timestamp.isoformat()]
        
        # Find values for this timestamp
        temp_val = next((p.temperature for p in weather_data.temperature.data if p.timestamp == timestamp), None)
        precip_val = next((p.precipitation for p in weather_data.precipitation.data if p.timestamp == timestamp), None)
        wind_val = next((p.wind_speed for p in weather_data.wind_speed.data if p.timestamp == timestamp), None)
        aqi_val = next((p.air_quality_index for p in weather_data.air_quality.data if p.timestamp == timestamp), None)
        
        row.extend([temp_val, precip_val, wind_val, aqi_val])
        writer.writerow(row)
    
    # Add probabilities if requested
    if include_probabilities:
        writer.writerow([])
        writer.writerow(["Probability Metrics"])
        writer.writerow(["High Temperature (>90°F)", weather_data.probabilities.high_temperature_prob])
        writer.writerow(["Heavy Rain (>50mm/day)", weather_data.probabilities.heavy_rain_prob])
        writer.writerow(["Poor Air Quality (AQI>100)", weather_data.probabilities.poor_air_quality_prob])
        writer.writerow(["High Wind (>25mph)", weather_data.probabilities.high_wind_prob])
    
    return output.getvalue().encode('utf-8')


def generate_json_export(weather_data, include_statistics, include_probabilities, processor):
    """Generate JSON export data"""
    data = {
        "weather_data": {
            "temperature": {
                "unit": weather_data.temperature.unit,
                "data": [
                    {
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.temperature
                    }
                    for point in weather_data.temperature.data
                ]
            },
            "precipitation": {
                "unit": weather_data.precipitation.unit,
                "data": [
                    {
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.precipitation
                    }
                    for point in weather_data.precipitation.data
                ]
            },
            "wind_speed": {
                "unit": weather_data.wind_speed.unit,
                "data": [
                    {
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.wind_speed
                    }
                    for point in weather_data.wind_speed.data
                ]
            },
            "air_quality": {
                "unit": weather_data.air_quality.unit,
                "data": [
                    {
                        "timestamp": point.timestamp.isoformat(),
                        "value": point.air_quality_index
                    }
                    for point in weather_data.air_quality.data
                ]
            }
        }
    }
    
    if include_probabilities:
        data["probabilities"] = {
            "high_temperature_prob": weather_data.probabilities.high_temperature_prob,
            "heavy_rain_prob": weather_data.probabilities.heavy_rain_prob,
            "poor_air_quality_prob": weather_data.probabilities.poor_air_quality_prob,
            "high_wind_prob": weather_data.probabilities.high_wind_prob
        }
    
    return json.dumps(data, indent=2).encode('utf-8')


def generate_excel_export(weather_data, include_statistics, include_probabilities, processor):
    """Generate Excel export data (placeholder - would need openpyxl)"""
    # For now, return CSV data with Excel content type
    # In production, implement proper Excel generation with openpyxl
    return generate_csv_export(weather_data, include_statistics, include_probabilities, processor)


def generate_batch_zip_export(all_data, start, end):
    """Generate ZIP file containing data for all locations"""
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for location_key, data in all_data.items():
            if "error" in data:
                # Add error file
                error_content = f"Error processing location {location_key}: {data['error']}"
                zip_file.writestr(f"{location_key}_error.txt", error_content)
            else:
                # Add JSON data file
                json_content = json.dumps({
                    "location": data["location"],
                    "weather_data": {
                        "temperature": {
                            "unit": data["weather_data"].temperature.unit,
                            "data": [
                                {"timestamp": p.timestamp.isoformat(), "value": p.temperature}
                                for p in data["weather_data"].temperature.data
                            ]
                        },
                        "precipitation": {
                            "unit": data["weather_data"].precipitation.unit,
                            "data": [
                                {"timestamp": p.timestamp.isoformat(), "value": p.precipitation}
                                for p in data["weather_data"].precipitation.data
                            ]
                        }
                    },
                    "probabilities": {
                        "high_temperature_prob": data["weather_data"].probabilities.high_temperature_prob,
                        "heavy_rain_prob": data["weather_data"].probabilities.heavy_rain_prob,
                        "poor_air_quality_prob": data["weather_data"].probabilities.poor_air_quality_prob,
                        "high_wind_prob": data["weather_data"].probabilities.high_wind_prob
                    }
                }, indent=2)
                
                zip_file.writestr(f"{location_key}.json", json_content)
    
    zip_buffer.seek(0)
    return zip_buffer.read()


def generate_batch_json_export(all_data, start, end):
    """Generate JSON export for batch data"""
    export_data = {
        "date_range": {"start": start.isoformat(), "end": end.isoformat()},
        "locations": {}
    }
    
    for location_key, data in all_data.items():
        if "error" in data:
            export_data["locations"][location_key] = {"error": data["error"]}
        else:
            export_data["locations"][location_key] = {
                "location": data["location"],
                "weather_data": {
                    "temperature": {
                        "unit": data["weather_data"].temperature.unit,
                        "data": [
                            {"timestamp": p.timestamp.isoformat(), "value": p.temperature}
                            for p in data["weather_data"].temperature.data
                        ]
                    }
                },
                "probabilities": {
                    "high_temperature_prob": data["weather_data"].probabilities.high_temperature_prob,
                    "heavy_rain_prob": data["weather_data"].probabilities.heavy_rain_prob,
                    "poor_air_quality_prob": data["weather_data"].probabilities.poor_air_quality_prob,
                    "high_wind_prob": data["weather_data"].probabilities.high_wind_prob
                }
            }
    
    return json.dumps(export_data, indent=2).encode('utf-8')


# Initialize services function
def initialize_export_services(aggregator: NASADataAggregator):
    """Initialize export services"""
    global nasa_data_aggregator
    nasa_data_aggregator = aggregator