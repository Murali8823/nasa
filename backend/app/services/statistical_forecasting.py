"""
Statistical Weather Forecasting Service
Implements probabilistic forecasting using historical NASA POWER data
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from scipy import stats
import logging

logger = logging.getLogger(__name__)

# Try to import sklearn, fall back to simple linear regression if not available
try:
    from sklearn.linear_model import LinearRegression
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("sklearn not available, using simple linear regression")

class StatisticalWeatherForecaster:
    """
    Probabilistic weather forecasting using historical data analysis
    Based on NASA POWER API data with statistical modeling
    """
    
    def __init__(self):
        self.data_cache = {}
        self.min_years_required = 10  # Minimum years for reliable statistics
        
    def clean_weather_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate weather data according to methodology
        
        Args:
            df: Raw weather dataframe with columns [Date, T2M, RH2M, PRECTOTCORR, WS2M]
            
        Returns:
            Cleaned dataframe ready for analysis
        """
        logger.info(f"Cleaning weather data with {len(df)} records")
        
        # Step 1: Parse and filter
        df = df.copy()
        df['Date'] = pd.to_datetime(df['Date'])
        df['Year'] = df['Date'].dt.year
        df['Month'] = df['Date'].dt.month
        df['Day'] = df['Date'].dt.day
        df['DayOfYear'] = df['Date'].dt.dayofyear
        
        # Remove records with missing critical values
        critical_cols = ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
        initial_count = len(df)
        df = df.dropna(subset=critical_cols)
        logger.info(f"Removed {initial_count - len(df)} records with missing values")
        
        # Keep only years >= 1985 for satellite consistency
        df = df[df['Year'] >= 1985]
        
        # Step 2: Sanity checks and outlier removal
        df = df[
            (df['T2M'] >= -30) & (df['T2M'] <= 55) &  # Temperature bounds
            (df['RH2M'] >= 0) & (df['RH2M'] <= 100) &  # Humidity bounds
            (df['PRECTOTCORR'] >= 0) & (df['PRECTOTCORR'] <= 500) &  # Precipitation bounds
            (df['WS2M'] >= 0) & (df['WS2M'] <= 60)  # Wind speed bounds
        ]
        
        # Step 3: Fill small gaps with linear interpolation
        for col in critical_cols:
            df[col] = df[col].interpolate(method='linear', limit=3)
        
        # Final cleanup
        df = df.dropna(subset=critical_cols)
        df = df.sort_values('Date').reset_index(drop=True)
        
        logger.info(f"Cleaned data: {len(df)} records from {df['Year'].min()} to {df['Year'].max()}")
        return df
    
    def extract_historical_window(self, df: pd.DataFrame, target_date: datetime, 
                                window_days: int = 7) -> pd.DataFrame:
        """
        Extract historical samples within a window around the target date
        
        Args:
            df: Cleaned weather dataframe
            target_date: Target date for prediction
            window_days: ±days window around target date
            
        Returns:
            Historical samples for the target period
        """
        target_day_of_year = target_date.timetuple().tm_yday
        
        # Handle year boundaries (e.g., Dec 31 - Jan 7)
        samples = df[
            (np.abs(df['DayOfYear'] - target_day_of_year) <= window_days) |
            (np.abs(df['DayOfYear'] - target_day_of_year - 365) <= window_days) |
            (np.abs(df['DayOfYear'] - target_day_of_year + 365) <= window_days)
        ].copy()
        
        logger.info(f"Extracted {len(samples)} historical samples for day {target_day_of_year} ±{window_days} days")
        return samples
    
    def estimate_distribution_parameters(self, samples: pd.DataFrame, 
                                       variable: str, target_year: int) -> Dict:
        """
        Estimate distribution parameters with trend adjustment
        
        Args:
            samples: Historical samples
            variable: Weather variable (T2M, RH2M, PRECTOTCORR, WS2M)
            target_year: Year for prediction
            
        Returns:
            Dictionary with distribution parameters and trend info
        """
        if len(samples) < 10:
            raise ValueError(f"Insufficient data: only {len(samples)} samples available")
        
        values = samples[variable].values
        years = samples['Year'].values
        
        # Basic statistics
        mean_value = np.mean(values)
        std_value = np.std(values, ddof=1)
        
        # Linear trend analysis
        if len(np.unique(years)) > 1:
            if SKLEARN_AVAILABLE:
                lr = LinearRegression()
                lr.fit(years.reshape(-1, 1), values)
                trend_slope = lr.coef_[0]
                trend_r2 = lr.score(years.reshape(-1, 1), values)
            else:
                # Simple linear regression using numpy
                trend_slope, intercept = np.polyfit(years, values, 1)
                y_pred = trend_slope * years + intercept
                ss_res = np.sum((values - y_pred) ** 2)
                ss_tot = np.sum((values - np.mean(values)) ** 2)
                trend_r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
        else:
            trend_slope = 0.0
            trend_r2 = 0.0
        
        # Adjust mean for target year
        reference_year = np.mean(years)
        adjusted_mean = mean_value + trend_slope * (target_year - reference_year)
        
        return {
            'variable': variable,
            'n_samples': len(samples),
            'historical_mean': mean_value,
            'adjusted_mean': adjusted_mean,
            'std_dev': std_value,
            'trend_slope': trend_slope,
            'trend_r2': trend_r2,
            'year_range': (int(years.min()), int(years.max())),
            'reference_year': reference_year
        }
    
    def calculate_probabilities(self, params: Dict, thresholds: List[float]) -> Dict:
        """
        Calculate exceedance probabilities using normal distribution
        
        Args:
            params: Distribution parameters from estimate_distribution_parameters
            thresholds: List of threshold values
            
        Returns:
            Dictionary with probability calculations
        """
        mean = params['adjusted_mean']
        std = params['std_dev']
        
        probabilities = {}
        for threshold in thresholds:
            # P(X > threshold) = 1 - CDF(threshold)
            prob_exceed = 1 - stats.norm.cdf(threshold, loc=mean, scale=std)
            probabilities[f'P_gt_{threshold}'] = float(prob_exceed)
            
            # Also calculate P(X < threshold) for completeness
            prob_below = stats.norm.cdf(threshold, loc=mean, scale=std)
            probabilities[f'P_lt_{threshold}'] = float(prob_below)
        
        return probabilities
    
    def bootstrap_uncertainty(self, samples: pd.DataFrame, variable: str, 
                            n_bootstrap: int = 1000, confidence_level: float = 0.9) -> Dict:
        """
        Bootstrap resampling for uncertainty quantification
        
        Args:
            samples: Historical samples
            variable: Weather variable
            n_bootstrap: Number of bootstrap iterations
            confidence_level: Confidence level (0.9 for 90% CI)
            
        Returns:
            Dictionary with confidence intervals
        """
        values = samples[variable].values
        bootstrap_means = []
        bootstrap_stds = []
        
        np.random.seed(42)  # For reproducibility
        
        for _ in range(n_bootstrap):
            resampled = np.random.choice(values, size=len(values), replace=True)
            bootstrap_means.append(np.mean(resampled))
            bootstrap_stds.append(np.std(resampled, ddof=1))
        
        # Calculate confidence intervals
        alpha = 1 - confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        mean_ci = np.percentile(bootstrap_means, [lower_percentile, upper_percentile])
        std_ci = np.percentile(bootstrap_stds, [lower_percentile, upper_percentile])
        
        return {
            'mean_ci_lower': float(mean_ci[0]),
            'mean_ci_upper': float(mean_ci[1]),
            'std_ci_lower': float(std_ci[0]),
            'std_ci_upper': float(std_ci[1]),
            'confidence_level': confidence_level,
            'n_bootstrap': n_bootstrap
        }
    
    def generate_forecast(self, df: pd.DataFrame, target_date: datetime, 
                         variables: List[str] = None, window_days: int = 7) -> Dict:
        """
        Generate complete probabilistic forecast for target date
        
        Args:
            df: Historical weather data
            target_date: Date for prediction
            variables: List of variables to forecast (default: all)
            window_days: Window size for historical sampling
            
        Returns:
            Complete forecast dictionary
        """
        if variables is None:
            variables = ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
        
        # Clean the data
        df_clean = self.clean_weather_data(df)
        
        if len(df_clean) < 365 * self.min_years_required:
            raise ValueError(f"Insufficient data: need at least {self.min_years_required} years")
        
        # Extract historical window
        samples = self.extract_historical_window(df_clean, target_date, window_days)
        
        forecast_results = {
            'target_date': target_date.isoformat(),
            'target_year': target_date.year,
            'window_days': window_days,
            'data_period': {
                'start_year': int(df_clean['Year'].min()),
                'end_year': int(df_clean['Year'].max()),
                'total_records': len(df_clean),
                'window_samples': len(samples)
            },
            'variables': {}
        }
        
        # Generate forecast for each variable
        for variable in variables:
            try:
                # Estimate parameters
                params = self.estimate_distribution_parameters(samples, variable, target_date.year)
                
                # Define thresholds based on variable type
                if variable == 'T2M':  # Temperature
                    thresholds = [20, 25, 30, 35, 40]
                elif variable == 'RH2M':  # Humidity
                    thresholds = [30, 50, 70, 80, 90]
                elif variable == 'PRECTOTCORR':  # Precipitation
                    thresholds = [0.1, 1, 5, 10, 25]
                elif variable == 'WS2M':  # Wind speed
                    thresholds = [5, 10, 15, 20, 25]
                else:
                    thresholds = [params['adjusted_mean']]  # Default to mean
                
                # Calculate probabilities
                probabilities = self.calculate_probabilities(params, thresholds)
                
                # Bootstrap uncertainty
                uncertainty = self.bootstrap_uncertainty(samples, variable)
                
                # Combine results
                forecast_results['variables'][variable] = {
                    **params,
                    'probabilities': probabilities,
                    'uncertainty': uncertainty,
                    'thresholds': thresholds
                }
                
            except Exception as e:
                logger.error(f"Error forecasting {variable}: {str(e)}")
                forecast_results['variables'][variable] = {
                    'error': str(e),
                    'status': 'failed'
                }
        
        return forecast_results
    
    def evaluate_model(self, df: pd.DataFrame, test_years: List[int] = None, 
                      variables: List[str] = None) -> Dict:
        """
        Evaluate model performance using rolling validation
        
        Args:
            df: Historical weather data
            test_years: Years to use for testing (default: last 5 years)
            variables: Variables to evaluate
            
        Returns:
            Evaluation metrics
        """
        if test_years is None:
            max_year = df['Year'].max()
            test_years = list(range(max_year - 4, max_year + 1))
        
        if variables is None:
            variables = ['T2M', 'RH2M', 'PRECTOTCORR', 'WS2M']
        
        evaluation_results = {
            'test_years': test_years,
            'variables': {},
            'overall_metrics': {}
        }
        
        for variable in variables:
            mae_scores = []
            bias_scores = []
            
            for test_year in test_years:
                # Split data
                train_data = df[df['Year'] < test_year]
                test_data = df[df['Year'] == test_year]
                
                if len(train_data) < 365 * 5 or len(test_data) < 50:
                    continue
                
                # Generate predictions for test year
                year_mae = []
                year_bias = []
                
                for _, test_row in test_data.iterrows():
                    try:
                        target_date = test_row['Date']
                        actual_value = test_row[variable]
                        
                        # Generate forecast using only training data
                        samples = self.extract_historical_window(train_data, target_date)
                        if len(samples) < 10:
                            continue
                        
                        params = self.estimate_distribution_parameters(samples, variable, test_year)
                        predicted_value = params['adjusted_mean']
                        
                        # Calculate errors
                        mae = abs(predicted_value - actual_value)
                        bias = predicted_value - actual_value
                        
                        year_mae.append(mae)
                        year_bias.append(bias)
                        
                    except Exception as e:
                        logger.warning(f"Evaluation error for {variable} on {target_date}: {str(e)}")
                        continue
                
                if year_mae:
                    mae_scores.extend(year_mae)
                    bias_scores.extend(year_bias)
            
            # Calculate overall metrics
            if mae_scores:
                evaluation_results['variables'][variable] = {
                    'mae': float(np.mean(mae_scores)),
                    'rmse': float(np.sqrt(np.mean([x**2 for x in mae_scores]))),
                    'bias': float(np.mean(bias_scores)),
                    'n_predictions': len(mae_scores)
                }
        
        return evaluation_results


def create_mock_nasa_power_data(lat: float, lon: float, start_year: int = 1985, 
                               end_year: int = 2024) -> pd.DataFrame:
    """
    Create mock NASA POWER data for testing
    This would be replaced with actual NASA POWER API calls
    """
    # Create a consistent seed based on location, but keep it within valid range
    seed = int(abs(lat * 1000 + lon * 1000)) % (2**31 - 1)
    np.random.seed(seed)
    
    dates = pd.date_range(f'{start_year}-01-01', f'{end_year}-12-31', freq='D')
    n_days = len(dates)
    
    # Generate realistic seasonal patterns
    day_of_year = np.array([d.timetuple().tm_yday for d in dates])
    
    # Temperature with seasonal cycle
    temp_seasonal = 20 + 15 * np.sin(2 * np.pi * (day_of_year - 80) / 365)
    temp_noise = np.random.normal(0, 3, n_days)
    temp_trend = 0.02 * (np.arange(n_days) / 365)  # 0.02°C per year warming
    temperature = temp_seasonal + temp_noise + temp_trend
    
    # Humidity (inverse correlation with temperature)
    humidity = 70 - 0.5 * (temperature - 20) + np.random.normal(0, 10, n_days)
    humidity = np.clip(humidity, 10, 95)
    
    # Precipitation (seasonal with random events)
    precip_base = 2 + 3 * np.sin(2 * np.pi * (day_of_year - 150) / 365)
    precip_events = np.random.exponential(0.5, n_days)
    precipitation = np.where(np.random.random(n_days) < 0.3, precip_base + precip_events, 0)
    
    # Wind speed
    wind_seasonal = 8 + 3 * np.sin(2 * np.pi * (day_of_year - 30) / 365)
    wind_noise = np.random.gamma(2, 2, n_days)
    wind_speed = wind_seasonal + wind_noise
    
    return pd.DataFrame({
        'Date': dates,
        'T2M': temperature,
        'RH2M': humidity,
        'PRECTOTCORR': precipitation,
        'WS2M': wind_speed
    })