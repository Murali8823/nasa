"""
Statistical Forecasting API Endpoints
Provides probabilistic weather forecasting capabilities
"""

from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from typing import List, Optional
import logging

from ..services.statistical_forecasting import StatisticalWeatherForecaster, create_mock_nasa_power_data
from ..models.api_models import LocationInfo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/statistical-forecast", tags=["Statistical Forecasting"])

# Initialize forecaster
forecaster = StatisticalWeatherForecaster()

@router.get("/forecast")
async def get_statistical_forecast(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lon: float = Query(..., description="Longitude", ge=-180, le=180),
    target_date: str = Query(..., description="Target date (YYYY-MM-DD)"),
    variables: Optional[str] = Query("T2M,RH2M,PRECTOTCORR,WS2M", description="Comma-separated variables"),
    window_days: int = Query(7, description="Window size in days", ge=1, le=30),
    start_year: int = Query(1985, description="Start year for historical data", ge=1980, le=2020),
    end_year: int = Query(2024, description="End year for historical data", ge=2020, le=2024)
):
    """
    Generate statistical weather forecast for a specific location and date
    
    This endpoint implements a comprehensive probabilistic forecasting methodology:
    1. Loads historical NASA POWER data for the location
    2. Cleans and validates the data
    3. Extracts samples within a seasonal window around the target date
    4. Estimates distribution parameters with trend adjustment
    5. Calculates exceedance probabilities
    6. Provides uncertainty quantification via bootstrap
    
    Returns detailed forecast with probabilities and confidence intervals.
    """
    try:
        # Parse target date
        try:
            target_datetime = datetime.strptime(target_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
        
        # Validate date range
        if target_datetime.year < start_year or target_datetime.year > end_year + 10:
            raise HTTPException(
                status_code=400, 
                detail=f"Target date must be within reasonable range of historical data"
            )
        
        # Parse variables
        variable_list = [v.strip() for v in variables.split(",")]
        valid_variables = ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
        invalid_vars = [v for v in variable_list if v not in valid_variables]
        if invalid_vars:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid variables: {invalid_vars}. Valid options: {valid_variables}"
            )
        
        logger.info(f"Generating forecast for {lat:.4f}, {lon:.4f} on {target_date}")
        
        # Load historical data (mock data for now - replace with NASA POWER API)
        historical_data = create_mock_nasa_power_data(lat, lon, start_year, end_year)
        
        # Generate forecast
        forecast_result = forecaster.generate_forecast(
            df=historical_data,
            target_date=target_datetime,
            variables=variable_list,
            window_days=window_days
        )
        
        # Add location info
        forecast_result['location'] = {
            'latitude': lat,
            'longitude': lon,
            'name': f"Location {lat:.4f}, {lon:.4f}"
        }
        
        # Add methodology info
        forecast_result['methodology'] = {
            'type': 'statistical_probabilistic',
            'description': 'Historical data analysis with trend adjustment and bootstrap uncertainty',
            'data_source': 'NASA POWER (simulated)',
            'window_method': f'±{window_days} days seasonal window',
            'trend_adjustment': 'Linear regression on historical years',
            'uncertainty_method': 'Bootstrap resampling (1000 iterations)',
            'distribution_assumption': 'Normal distribution'
        }
        
        return {
            'success': True,
            'forecast': forecast_result,
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        logger.error(f"Validation error in statistical forecast: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating statistical forecast: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error generating forecast")

@router.get("/evaluate")
async def evaluate_forecast_model(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lon: float = Query(..., description="Longitude", ge=-180, le=180),
    test_years: Optional[str] = Query("2020,2021,2022,2023,2024", description="Comma-separated test years"),
    variables: Optional[str] = Query("T2M,RH2M,PRECTOTCORR,WS2M", description="Comma-separated variables"),
    start_year: int = Query(1985, description="Start year for historical data", ge=1980, le=2015),
    end_year: int = Query(2024, description="End year for historical data", ge=2020, le=2024)
):
    """
    Evaluate statistical forecast model performance using historical validation
    
    This endpoint performs rolling validation:
    1. Splits data into training and test periods
    2. Generates forecasts using only training data
    3. Compares predictions with actual observations
    4. Calculates performance metrics (MAE, RMSE, bias)
    
    Returns comprehensive evaluation metrics for model calibration.
    """
    try:
        # Parse test years
        try:
            test_year_list = [int(y.strip()) for y in test_years.split(",")]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid test years format")
        
        # Parse variables
        variable_list = [v.strip() for v in variables.split(",")]
        valid_variables = ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
        invalid_vars = [v for v in variable_list if v not in valid_variables]
        if invalid_vars:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid variables: {invalid_vars}. Valid options: {valid_variables}"
            )
        
        logger.info(f"Evaluating model for {lat:.4f}, {lon:.4f} on years {test_year_list}")
        
        # Load historical data
        historical_data = create_mock_nasa_power_data(lat, lon, start_year, end_year)
        
        # Evaluate model
        evaluation_result = forecaster.evaluate_model(
            df=historical_data,
            test_years=test_year_list,
            variables=variable_list
        )
        
        # Add location and methodology info
        evaluation_result['location'] = {
            'latitude': lat,
            'longitude': lon,
            'name': f"Location {lat:.4f}, {lon:.4f}"
        }
        
        evaluation_result['evaluation_method'] = {
            'type': 'rolling_validation',
            'description': 'Train on historical data, test on specified years',
            'metrics': {
                'MAE': 'Mean Absolute Error',
                'RMSE': 'Root Mean Square Error', 
                'Bias': 'Mean prediction bias (positive = overestimate)'
            }
        }
        
        return {
            'success': True,
            'evaluation': evaluation_result,
            'evaluated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error evaluating forecast model: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during evaluation")

@router.get("/probability-analysis")
async def get_probability_analysis(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lon: float = Query(..., description="Longitude", ge=-180, le=180),
    variable: str = Query(..., description="Weather variable (T2M, RH2M, PRECTOTCORR, WS2M)"),
    month: int = Query(..., description="Target month (1-12)", ge=1, le=12),
    thresholds: str = Query(..., description="Comma-separated threshold values"),
    years_ahead: int = Query(1, description="Years into future", ge=0, le=10)
):
    """
    Analyze probability distributions for a specific variable and month
    
    This endpoint provides detailed probability analysis:
    1. Extracts all historical data for the specified month
    2. Analyzes distribution characteristics and trends
    3. Projects probabilities for future years
    4. Provides detailed statistical summaries
    
    Useful for climate risk assessment and long-term planning.
    """
    try:
        # Validate inputs
        if variable not in ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']:
            raise HTTPException(status_code=400, detail="Invalid variable")
        
        try:
            threshold_list = [float(t.strip()) for t in thresholds.split(",")]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid threshold format")
        
        # Load historical data
        historical_data = create_mock_nasa_power_data(lat, lon, 1985, 2024)
        
        # Filter for target month
        historical_data['Month'] = historical_data['Date'].dt.month
        month_data = historical_data[historical_data['Month'] == month].copy()
        
        if len(month_data) < 50:
            raise HTTPException(status_code=400, detail="Insufficient data for analysis")
        
        # Calculate target year
        target_year = datetime.now().year + years_ahead
        
        # Estimate parameters for the month
        samples = month_data
        params = forecaster.estimate_distribution_parameters(samples, variable, target_year)
        
        # Calculate probabilities
        probabilities = forecaster.calculate_probabilities(params, threshold_list)
        
        # Bootstrap uncertainty
        uncertainty = forecaster.bootstrap_uncertainty(samples, variable)
        
        # Historical statistics by decade
        decades = {}
        for decade_start in range(1980, 2030, 10):
            decade_data = month_data[
                (month_data['Date'].dt.year >= decade_start) & 
                (month_data['Date'].dt.year < decade_start + 10)
            ]
            if len(decade_data) > 0:
                decades[f"{decade_start}s"] = {
                    'mean': float(decade_data[variable].mean()),
                    'std': float(decade_data[variable].std()),
                    'min': float(decade_data[variable].min()),
                    'max': float(decade_data[variable].max()),
                    'count': len(decade_data)
                }
        
        return {
            'success': True,
            'analysis': {
                'location': {
                    'latitude': lat,
                    'longitude': lon,
                    'name': f"Location {lat:.4f}, {lon:.4f}"
                },
                'variable': variable,
                'month': month,
                'target_year': target_year,
                'parameters': params,
                'probabilities': probabilities,
                'uncertainty': uncertainty,
                'thresholds': threshold_list,
                'historical_decades': decades,
                'sample_size': len(month_data)
            },
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in probability analysis: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during analysis")

@router.get("/climate-summary")
async def get_climate_summary(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lon: float = Query(..., description="Longitude", ge=-180, le=180),
    start_year: int = Query(1985, description="Start year", ge=1980, le=2020),
    end_year: int = Query(2024, description="End year", ge=2020, le=2024)
):
    """
    Generate comprehensive climate summary for a location
    
    Provides:
    - Monthly climatology (means, extremes, trends)
    - Seasonal patterns and variability
    - Long-term trends and change rates
    - Extreme event frequencies
    - Inter-annual variability metrics
    """
    try:
        logger.info(f"Generating climate summary for {lat:.4f}, {lon:.4f}")
        
        # Load historical data
        historical_data = create_mock_nasa_power_data(lat, lon, start_year, end_year)
        
        # Clean data
        clean_data = forecaster.clean_weather_data(historical_data)
        
        # Monthly climatology
        monthly_stats = {}
        for month in range(1, 13):
            month_data = clean_data[clean_data['Month'] == month]
            
            monthly_stats[month] = {}
            for var in ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']:
                values = month_data[var].values
                if len(values) > 0:
                    monthly_stats[month][var] = {
                        'mean': float(np.mean(values)),
                        'std': float(np.std(values)),
                        'min': float(np.min(values)),
                        'max': float(np.max(values)),
                        'p10': float(np.percentile(values, 10)),
                        'p90': float(np.percentile(values, 90)),
                        'count': len(values)
                    }
        
        # Annual trends
        annual_data = clean_data.groupby('Year').agg({
            'T2M': ['mean', 'min', 'max'],
            'RH2M': 'mean',
            'PRECTOTCORR': ['sum', 'max'],
            'WS2M': 'mean'
        }).round(2)
        
        # Calculate trends
        trends = {}
        years = annual_data.index.values
        for var in ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']:
            if var == 'T2M':
                for stat in ['mean', 'min', 'max']:
                    values = annual_data[(var, stat)].values
                    slope = np.polyfit(years, values, 1)[0]
                    trends[f'{var}_{stat}'] = {
                        'slope_per_year': float(slope),
                        'slope_per_decade': float(slope * 10),
                        'total_change': float(slope * (years[-1] - years[0]))
                    }
            else:
                stat = 'sum' if var == 'PRECTOTCORR' else 'mean'
                values = annual_data[(var, stat)].values
                slope = np.polyfit(years, values, 1)[0]
                trends[f'{var}_{stat}'] = {
                    'slope_per_year': float(slope),
                    'slope_per_decade': float(slope * 10),
                    'total_change': float(slope * (years[-1] - years[0]))
                }
        
        return {
            'success': True,
            'climate_summary': {
                'location': {
                    'latitude': lat,
                    'longitude': lon,
                    'name': f"Location {lat:.4f}, {lon:.4f}"
                },
                'period': {
                    'start_year': start_year,
                    'end_year': end_year,
                    'total_years': end_year - start_year + 1,
                    'total_records': len(clean_data)
                },
                'monthly_climatology': monthly_stats,
                'long_term_trends': trends,
                'data_quality': {
                    'completeness': len(clean_data) / ((end_year - start_year + 1) * 365) * 100,
                    'variables_available': ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
                }
            },
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating climate summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error generating summary")