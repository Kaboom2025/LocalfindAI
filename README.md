# PlaceFindAI

A full-stack business discovery application that uses AI-powered natural language search with Google Maps integration.

## Quick Start

### Prerequisites
- Node.js 18+ and npm
- Python 3.8+
- Google Maps API key
- OpenAI API key (optional - app works without it)

### 1. Install Dependencies

```bash
# Install Node.js dependencies for the frontend
npm install

# Set up Python backend
cd python
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

### 2. Environment Setup

Create a `.env.local` file in the project root:

```bash
# Google Maps API Key (required)
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
MAPS_API_KEY=your_google_maps_api_key_here  # Alternative key name

# OpenAI API Key (optional - app works without it)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_KEY=your_openai_api_key_here  # Alternative key name

# Port configuration (optional, defaults to 5000)
PORT=5000
```

### 3. Run the Application

You need to run both the frontend and backend separately.

#### Frontend (React + Vite)
```bash
# In the main project directory
npm run build    # Build the frontend first
# or for development with hot reload:
npx vite         # Runs on http://localhost:5173
```

#### Backend Options

**Option 1: Python Backend (Default)**
```bash
# Method 1: Direct execution
cd python
source venv/bin/activate
python main.py

# Method 2: Using npm script
npm run dev      # Runs on http://localhost:5000

# Method 3: Using shell script
./start-python.sh
```

**Option 2: Node.js Backend (Legacy)**
```bash
npm run dev:node  # Runs on http://localhost:5000
```

#### Full Application
- Frontend: `http://localhost:5173` (development) or served by backend (production)
- Backend API: `http://localhost:3001` (or your specified PORT)

**For Development**: 
1. Run backend first: `npm run dev` (starts on port 3001)
2. Run frontend: `npx vite` (starts on port 5173, proxies API calls to backend)
3. Access the app at `http://localhost:5173`

**For Production**: The backend serves the built frontend automatically at `http://localhost:3001`

## Architecture

### Frontend (`client/`)
- **React 18** with TypeScript
- **Vite** for fast development and building
- **Tailwind CSS** for styling
- **Shadcn/ui** components
- **TanStack Query** for server state management
- **Wouter** for routing

### Backend Options

#### Python Backend (`python/`) - **Default**
- **FastAPI** web framework
- **Uvicorn** ASGI server
- **OpenAI** for natural language processing
- **BeautifulSoup4** for web scraping
- **Requests** for HTTP calls

#### Node.js Backend (`server/`) - **Legacy**
- **Express.js** with TypeScript
- **Vite** integration for unified development

### Shared (`shared/`)
- **Zod** schemas for type-safe API contracts
- Shared TypeScript types

## Key Features

- **Natural Language Search**: "Find coffee shops with oat milk near me"
- **AI-Powered Analysis**: Analyzes business websites to verify they meet your criteria
- **Google Maps Integration**: Real location data and mapping
- **Fallback Strategy**: Works even when AI services are unavailable
- **Responsive Design**: Works on desktop and mobile

## API Endpoints

- `POST /api/search` - Search for businesses using natural language
- `GET /api/searches/recent` - Get recent search history
- `GET /api/businesses/:id` - Get specific business details
- `POST /api/geocode/reverse` - Convert coordinates to addresses

## Development Commands

```bash
# Development (Python backend)
npm run dev

# Development (Node.js backend)
npm run dev:node

# Build project
npm run build

# Production start (Python backend)
npm run start

# Production start (Node.js backend)
npm run start:node

# Type checking
npm run check

# Database operations (if using PostgreSQL)
npm run db:push
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GOOGLE_MAPS_API_KEY` | Google Maps Platform API key | Yes |
| `OPENAI_API_KEY` | OpenAI API key for AI features | No |
| `PORT` | Server port (default: 5000) | No |
| `NODE_ENV` | Environment (development/production) | No |
| `DATABASE_URL` | PostgreSQL connection string | No |

## Troubleshooting

### Python Backend Issues

1. **Module not found errors**:
   ```bash
   cd python
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Port already in use**:
   ```bash
   PORT=5001 npm run dev
   ```

3. **Permission errors on macOS/Linux**:
   ```bash
   chmod +x python/venv/bin/activate
   ```

### Node.js Backend Issues

1. **TypeScript errors**:
   ```bash
   npm run check
   ```

2. **Missing dependencies**:
   ```bash
   npm install
   ```

## Project Structure

```
PlaceFindAI/
├── client/                 # React frontend
│   ├── src/
│   │   ├── components/    # UI components
│   │   ├── hooks/         # React hooks
│   │   ├── pages/         # Page components
│   │   └── lib/           # Utilities
│   └── index.html
├── python/                # Python backend (default)
│   ├── services/          # Business logic services
│   ├── main.py           # FastAPI application
│   ├── routes.py         # API routes
│   ├── storage.py        # Data storage layer
│   ├── requirements.txt  # Python dependencies
│   └── venv/             # Python virtual environment
├── server/               # Node.js backend (legacy)
│   ├── services/         # Business logic services
│   ├── index.ts          # Express application
│   ├── routes.ts         # API routes
│   └── storage.ts        # Data storage layer
├── shared/               # Shared types and schemas
│   └── schema.ts
├── package.json          # Node.js dependencies and scripts
└── .env.local           # Environment variables (create this)
```

## Getting API Keys

### Google Maps API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the following APIs:
   - Maps JavaScript API
   - Places API
   - Geocoding API
4. Create credentials (API key)
5. Restrict the key to your domains for security

### OpenAI API Key (Optional)
1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Sign up or log in
3. Go to API Keys section
4. Create a new API key
5. Add billing information for usage

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and type checking
5. Submit a pull request

## License

MIT License - see LICENSE file for details