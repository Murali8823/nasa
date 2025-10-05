# NASA Earth Observation AI Dashboard

A web application that uses NASA Earth observation data to provide personalized dashboards showing the likelihood of specific weather conditions for any user-selected location and time, integrated with Google Gemini API for natural language conversation and explanations.

## Features

### 🌍 Interactive Earth Exploration
- **Click-to-select locations** on a beautiful interactive map
- **Real-time coordinate display** with location information
- **Smooth animations** and professional styling
- **Responsive design** that works on all devices

### 📊 Advanced Weather Analytics
- **Temperature, precipitation, wind speed, and air quality** visualization
- **Interactive charts** powered by Chart.js
- **Probability analysis** for extreme weather events
- **Historical data** with customizable date ranges
- **Export functionality** for CSV and JSON formats

### 🤖 AI-Powered Insights
- **Google Gemini AI integration** for natural language explanations
- **Context-aware responses** using current weather data
- **Desktop sidebar chat** and **mobile modal chat**
- **Automatic fallback** when backend is unavailable

### 🎨 Professional Desktop UI
- **macOS-style window frame** with traffic light buttons
- **Dark theme** with gradient backgrounds and neon accents
- **Real-time connection status** indicator
- **Smooth transitions** and hover effects
- **Touch-friendly** mobile interface

### 🔧 Robust Architecture
- **Automatic backend detection** with graceful fallbacks
- **Demo mode** with sample data when offline
- **Comprehensive error handling** with user-friendly messages
- **Performance optimizations** and caching

## Tech Stack

### Frontend
- React.js + TypeScript
- TailwindCSS for styling
- Leaflet.js for interactive maps
- Chart.js and Recharts for data visualization
- Framer Motion for animations

### Backend
- FastAPI (Python)
- NASA POWER API integration
- Google Gemini AI API
- Firebase Firestore for user data
- PostgreSQL for caching (optional)

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.11+
- Docker and Docker Compose

### Environment Setup

1. Copy the environment file:
```bash
cp .env.example .env
```

2. Fill in your API credentials:
   - NASA Earthdata Login credentials
   - Google Gemini API key
   - Firebase configuration

### Quick Start Options

#### Option 1: Automatic Startup (Recommended)
**Windows:**
```bash
start-dev.bat
```

**Linux/Mac:**
```bash
./start-dev.sh
```

#### Option 2: Manual Development Setup

1. **Backend Setup**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

2. **Frontend Setup**
```bash
cd frontend
npm install
npm run dev
```

#### Option 3: Development with Docker

1. Start all services:
```bash
docker-compose up -d
```

2. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Manual Development Setup

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

#### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

## API Endpoints

- `GET /api/weather-data` - Retrieve weather data for location and date range
- `POST /api/gemini-chat` - Chat with AI assistant about weather data
- `GET /health` - Health check endpoint

## Project Structure

```
├── frontend/                 # React TypeScript frontend
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API services
│   │   ├── types/           # TypeScript definitions
│   │   └── utils/           # Utility functions
│   └── public/              # Static assets
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── models/         # Data models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utility functions
│   └── tests/              # Backend tests
└── .kiro/specs/            # Feature specifications
```

## Contributing

1. Review the feature specifications in `.kiro/specs/nasa-earth-dashboard/`
2. Follow the implementation tasks outlined in `tasks.md`
3. Write tests for new functionality
4. Submit pull requests with clear descriptions

## License

MIT License - see LICENSE file for details
### 🌐 
Access Points
- **Frontend Application**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🎯 How to Use

1. **Start the application** using one of the startup methods above
2. **Check connection status** - look for the green "Live Data" indicator in the title bar
3. **Select a location** by clicking anywhere on the map
4. **View weather data** by clicking "View Weather" or switching to Dashboard tab
5. **Chat with AI** using the sidebar chat (desktop) or chat button (mobile)
6. **Export data** using the export button in the sidebar
7. **Adjust date range** using the date inputs in the dashboard

## 🔧 Troubleshooting

### Backend Connection Issues
If you see "Demo Mode" in the connection status:

1. **Check if backend is running:**
```bash
curl http://localhost:8000/health
```

2. **Verify backend logs** for any errors

3. **Check API keys** in backend/.env file:
   - NASA_USERNAME and NASA_PASSWORD
   - GEMINI_API_KEY

4. **Restart backend server** if needed

### Frontend Issues
- **Clear browser cache** if you see old versions
- **Check browser console** for JavaScript errors
- **Verify Node.js version** (18+ required)
- **Reinstall dependencies** if needed:
```bash
cd frontend && npm install
```

### Common Error Messages
- **"Backend service unavailable"**: Backend server is not running
- **"Cannot connect to backend"**: Check if backend is on port 8000
- **"Demo data loaded"**: Backend connection failed, using sample data
- **"AI chat requires backend service"**: Start backend for AI functionality

## 🚀 Production Deployment

For production deployment, see [DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed instructions including:
- Docker production setup
- Environment configuration
- SSL/HTTPS setup
- Performance optimization
- Monitoring and logging

## 📱 Mobile Support

The application is fully responsive and includes:
- **Touch-friendly buttons** with proper sizing
- **Mobile bottom navigation** for easy access
- **Modal chat interface** optimized for mobile
- **Responsive grid layouts** that adapt to screen size
- **Landscape orientation support**

## 🎨 UI/UX Features

### Desktop Experience
- **Professional window frame** with macOS-style traffic lights
- **Gradient backgrounds** and subtle animations
- **Sidebar layout** with location info, export controls, and chat
- **Hover effects** and smooth transitions
- **Custom scrollbars** with themed styling

### Mobile Experience
- **Bottom navigation** with intuitive icons
- **Full-screen map** optimized for touch
- **Modal overlays** for chat and settings
- **Swipe gestures** and touch-friendly controls
- **Responsive typography** that scales with screen size

## 🔒 Security & Privacy

- **API keys** are stored securely on the backend
- **No sensitive data** is stored in the frontend
- **CORS protection** for API endpoints
- **Input validation** and sanitization
- **Error handling** that doesn't expose system details