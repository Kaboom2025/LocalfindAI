# Business Search Application

## Overview

This is a modern business discovery application that uses natural language processing to help users find local businesses. Users can search for businesses using conversational queries like "bakeries that sell gluten free near me" and get relevant results with interactive maps, detailed business information, and location-based filtering. The app combines AI-powered query processing with Google Maps integration to provide accurate, location-aware business recommendations.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: React with TypeScript for type safety and modern development
- **Routing**: Wouter for lightweight client-side routing
- **State Management**: TanStack Query (React Query) for server state management and caching
- **UI Components**: Shadcn/ui component library built on Radix UI primitives for accessible, customizable components
- **Styling**: Tailwind CSS with CSS variables for theming and responsive design
- **Build Tool**: Vite for fast development and optimized production builds

### Backend Architecture
- **Runtime**: Node.js with Express.js framework for API endpoints
- **Language**: TypeScript with ES modules for modern JavaScript features
- **Data Storage**: In-memory storage with interface abstraction for easy database migration
- **Development Server**: Custom Vite integration for unified development experience

### Core Features
- **Natural Language Search**: OpenAI GPT-5 integration to process conversational search queries
- **Location Services**: Browser geolocation API with Google Maps reverse geocoding
- **Interactive Maps**: Google Maps JavaScript API for displaying business locations and user interaction
- **Business Discovery**: Google Places API for finding businesses based on processed queries

### Database Design
The application uses Drizzle ORM with PostgreSQL schema definitions for:
- **Searches Table**: Stores user search history with query, location, and results
- **Businesses Table**: Comprehensive business data including location coordinates, ratings, contact information, and operational details
- **Type Safety**: Generated TypeScript types from schema definitions using Drizzle-Zod

### API Structure
- **POST /api/search**: Main search endpoint accepting natural language queries with optional location coordinates
- **POST /api/geocode/reverse**: Location services for converting coordinates to human-readable addresses
- **Validation**: Zod schemas for request/response validation and type safety

### External Dependencies

- **OpenAI API**: GPT-5 model for natural language query processing and business search optimization
- **Google Maps Platform**: 
  - Places API for business discovery and details
  - Maps JavaScript API for interactive map rendering
  - Geocoding API for location services
- **Neon Database**: PostgreSQL hosting service for production data storage
- **Development Tools**:
  - Replit integration for cloud development environment
  - ESBuild for fast TypeScript compilation
  - PostCSS with Autoprefixer for CSS processing

### Architecture Decisions

**Monorepo Structure**: Single repository with client, server, and shared code for simplified development and type sharing between frontend and backend.

**Memory Storage Pattern**: Abstracted storage interface allows switching from in-memory to PostgreSQL without changing business logic, supporting rapid prototyping and easy deployment.

**Natural Language Processing**: OpenAI integration transforms user-friendly queries into structured search parameters, improving user experience over traditional keyword-based search.

**Component-Based UI**: Shadcn/ui provides consistent, accessible components while maintaining customization flexibility through Tailwind CSS variables.

**Real-time Location**: Browser geolocation combined with reverse geocoding provides seamless location-aware search without requiring user input.