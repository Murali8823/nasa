#!/bin/sh

# Replace environment variables in built files
# This allows runtime configuration of the React app

# Default values
API_BASE_URL=${REACT_APP_API_BASE_URL:-"/api"}
ENVIRONMENT=${REACT_APP_ENVIRONMENT:-"production"}

# Find all JS files in the build directory and replace placeholders
find /usr/share/nginx/html -name "*.js" -exec sed -i "s|REACT_APP_API_BASE_URL_PLACEHOLDER|$API_BASE_URL|g" {} \;
find /usr/share/nginx/html -name "*.js" -exec sed -i "s|REACT_APP_ENVIRONMENT_PLACEHOLDER|$ENVIRONMENT|g" {} \;

echo "Environment variables configured:"
echo "API_BASE_URL: $API_BASE_URL"
echo "ENVIRONMENT: $ENVIRONMENT"

# Start nginx
exec "$@"