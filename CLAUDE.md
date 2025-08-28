# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

- **Start development server**: `npm run dev` - Runs both frontend and backend with hot reload
- **Build project**: `npm run build` - Builds frontend with Vite and backend with esbuild  
- **Start production**: `npm run start` - Runs the production build
- **Type checking**: `npm run check` - Runs TypeScript type checking across the project
- **Database migration**: `npm run db:push` - Push schema changes to database using Drizzle Kit

## Architecture Overview

This is a full-stack TypeScript monorepo for a business discovery application that uses AI-powered natural language search with Google Maps integration.

### Core Structure

**Monorepo Layout:**
- `client/` - React frontend with Vite build system
- `server/` - Express.js backend with TypeScript
- `shared/` - Shared types and schemas between frontend/backend

**Path Aliases:**
- `@/*` resolves to `client/src/*`
- `@shared/*` resolves to `shared/*`

### Key Technologies & Patterns

**Frontend Stack:**
- React 18 + TypeScript + Vite for fast development
- Wouter for lightweight routing (not React Router)
- TanStack Query for server state management and caching
- Shadcn/ui components built on Radix UI primitives
- Tailwind CSS for styling with CSS variables for theming

**Backend Architecture:**
- Express.js with custom Vite integration for unified dev experience
- Abstracted storage interface supporting both in-memory and PostgreSQL
- OpenAI GPT-5 integration for natural language query processing
- Google Maps Platform APIs (Places, Geocoding, Maps JavaScript)

**Database & Schema:**
- Drizzle ORM with PostgreSQL support
- Zod validation for type-safe API requests/responses
- Schema definitions in `shared/schema.ts` for type sharing

### Search Flow Architecture

The application implements a sophisticated 3-step search process:

1. **Business Type Extraction**: AI extracts broad business category from natural language query
2. **Google Places Search**: Searches for businesses using extracted category within 5-mile radius  
3. **AI-Powered Filtering**: Filters results based on specific criteria from original query
4. **Fallback Strategy**: Falls back to direct Google Places search if AI services unavailable

### API Endpoints

- `POST /api/search` - Main search endpoint with natural language processing
- `POST /api/geocode/reverse` - Convert coordinates to addresses
- `GET /api/searches/recent` - Get recent search history
- `GET /api/businesses/:id` - Get specific business details

### Environment Variables

Required for full functionality:
- `OPENAI_API_KEY` or `OPENAI_KEY` - For natural language processing
- `GOOGLE_MAPS_API_KEY` or `MAPS_API_KEY` - For Maps Platform services
- `DATABASE_URL` - PostgreSQL connection string (for production)
- `PORT` - Server port (defaults to 5000)

### Development Patterns

**Component Structure**: UI components use Shadcn/ui patterns with Radix primitives and Tailwind styling

**State Management**: Use TanStack Query for server state, React hooks for local state

**Error Handling**: Graceful degradation with fallback strategies for AI service failures

**Storage Pattern**: Abstracted storage interface allows seamless switching between in-memory development and PostgreSQL production

**Type Safety**: End-to-end type safety with shared Zod schemas and Drizzle ORM generated types