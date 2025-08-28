import json
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from storage import storage, InsertSearch, InsertBusiness
from services.openai_service import (
    QueryHandler,
    get_openai_client,
    # Keep legacy imports for backward compatibility during transition
    process_natural_language_query, 
    extract_business_type,
    analyze_multiple_businesses,
    filter_businesses_with_ai
)
from services.scraper import scraper_service
from services.maps import maps_service

class SearchRequest(BaseModel):
    query: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class SearchResponse(BaseModel):
    businesses: list
    query: str
    location: str
    totalResults: int

class GeolocationResponse(BaseModel):
    latitude: float
    longitude: float
    address: str

# Initialize the new pipeline components
_openai_client = None
_query_handler = None

def get_query_handler():
    global _openai_client, _query_handler
    if _query_handler is None:
        try:
            _openai_client = get_openai_client()
            _query_handler = QueryHandler(_openai_client)
            print("✅ QueryHandler initialized successfully")
        except Exception as e:
            print(f"⚠️  QueryHandler initialization failed: {e}")
            _query_handler = None
    return _query_handler

def register_routes(app: FastAPI):
    @app.post("/api/search")
    async def search_businesses(request: SearchRequest):
        try:
            query = request.query
            latitude = request.latitude
            longitude = request.longitude
            
            print(f"🔍 Search Request: query={query}, latitude={latitude}, longitude={longitude}")
            
            # Get user location context if coordinates provided
            user_location = ""
            if latitude and longitude:
                user_location = await maps_service.reverse_geocode(latitude, longitude)
                print(f"📍 User Location: {user_location}")
            
            # Try to use new QueryHandler pipeline first
            query_handler = get_query_handler()
            stored_businesses = []
            
            if query_handler:
                try:
                    print("🚀 Using new QueryHandler pipeline")
                    # Use the new pipeline architecture
                    business_matches = await query_handler.handle_query(query, user_location, latitude, longitude)
                    
                    if business_matches:
                        print(f"✅ Pipeline found {len(business_matches)} high-confidence matches")
                        
                        # Save detailed API response to file for debugging
                        import datetime
                        import os
                        
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        debug_dir = "/Users/saalik/Documents/Projects/PlaceFindAI/debug_logs"
                        os.makedirs(debug_dir, exist_ok=True)
                        
                        # Get debug info from query handler
                        debug_info = getattr(query_handler, 'last_debug_info', {})
                        
                        debug_data = {
                            "timestamp": timestamp,
                            "query": query,
                            "user_location": user_location,
                            "latitude": latitude,
                            "longitude": longitude,
                            "pipeline_stats": {
                                "total_found": debug_info.get('total_found', 0),
                                "filtered_count": debug_info.get('filtered_count', 0),
                                "final_matches": len(business_matches)
                            },
                            "business_matches": [],
                            "raw_ai_responses": debug_info.get('ai_responses', [])
                        }
                        
                        # Convert BusinessMatch objects to storage format
                        insert_businesses = []
                        for i, match in enumerate(business_matches):
                            # Add to debug log
                            debug_data["business_matches"].append({
                                "index": i,
                                "name": match.name,
                                "address": match.address,
                                "phone": match.phone,
                                "website": match.website,
                                "confidence_score": match.confidence_score,
                                "evidence": match.evidence,
                                "sources": match.sources
                            })
                            
                            insert_businesses.append(InsertBusiness(
                                name=match.name,
                                address=match.address or "Address not available",
                                latitude=latitude or 37.7749,  # Use provided or default location
                                longitude=longitude or -122.4194,
                                rating=None,
                                review_count=None,
                                description=f"Match confidence: {match.confidence_score:.2f}",
                                price_level="$",
                                phone_number=match.phone,
                                website=match.website,
                                opening_hours=None,
                                distance=None,
                                match_status='verified_match',
                                confidence=int(match.confidence_score * 100),
                                match_reasoning="; ".join(match.evidence[:3]) if match.evidence else "Pipeline analysis",
                                last_analyzed=None
                            ))
                        
                        # Save debug file
                        debug_file = os.path.join(debug_dir, f"api_response_{timestamp}.json")
                        with open(debug_file, 'w', encoding='utf-8') as f:
                            json.dump(debug_data, f, indent=2, ensure_ascii=False, default=str)
                        
                        print(f"🐞 Debug log saved: {debug_file}")
                        
                        stored_businesses = await storage.create_multiple_businesses(insert_businesses)
                        print(f"📦 Stored {len(stored_businesses)} pipeline results")
                        
                    else:
                        print("⚠️  Pipeline returned no results, falling back to legacy workflow")
                        raise Exception("No pipeline results")
                        
                except Exception as pipeline_error:
                    print(f"⚠️  Pipeline failed: {pipeline_error}, using legacy workflow")
                    query_handler = None  # Force fallback
            
            # Fallback to legacy workflow if pipeline unavailable or failed
            if not query_handler or not stored_businesses:
                print("🔄 Using legacy search workflow")
                
                # Default location for search if not provided
                search_lat = latitude or 37.7749  # Default to San Francisco
                search_lng = longitude or -122.4194
                
                # Step 1: Extract broad business type using AI (with fallback)
                business_type = query  # Default fallback
                processed_query = None
                use_ai_filtering = False
                
                try:
                    business_type = await extract_business_type(query)
                    print(f"📂 Extracted Business Type: {business_type}")
                    
                    # Step 2: Process original query to extract criteria
                    processed_query = await process_natural_language_query(query, user_location)
                    print(f"🎯 Extracted Criteria: {processed_query.criteria}")
                    use_ai_filtering = True
                except Exception as error:
                    print(f"⚠️  AI services unavailable, using fallback search with original query: {query}")
                    print(f"Error details: {error}")
                
                # Step 3: Search for broad business category using Google Places
                print(f"🔎 Google Places Search Query: {business_type}")
                all_businesses = await maps_service.search_places(
                    business_type,
                    search_lat,
                    search_lng,
                    15 * 1609  # 15 miles in meters
                )
                
                print(f"📋 Google Places Results: {len(all_businesses)} businesses found")
                
                # Step 4: Basic processing without advanced analysis
                analyzed_businesses = []
                for business in all_businesses:
                    business.match_status = 'limited_info'
                    business.confidence = 50 if use_ai_filtering else 0
                    business.match_reasoning = 'Legacy search results' if use_ai_filtering else 'AI services unavailable'
                    business.last_analyzed = None
                    analyzed_businesses.append(business)
                
                # Store businesses
                stored_businesses = await storage.create_multiple_businesses([
                    InsertBusiness(
                        name=business.name,
                        address=business.address,
                        latitude=business.latitude,
                        longitude=business.longitude,
                        rating=business.rating,
                        review_count=business.review_count,
                        description=business.description,
                        price_level=business.price_level,
                        phone_number=business.phone_number,
                        website=business.website,
                        opening_hours=business.opening_hours,
                        distance=business.distance,
                        match_status=business.match_status,
                        confidence=business.confidence,
                        match_reasoning=business.match_reasoning,
                        last_analyzed=business.last_analyzed
                    ) for business in analyzed_businesses
                ])
            
            # Store search record
            search_record = await storage.create_search(InsertSearch(
                query=query,
                location=user_location or f"{latitude or 37.7749}, {longitude or -122.4194}",
                results=json.dumps([{
                    "id": b.id,
                    "name": b.name,
                    "address": b.address,
                    "rating": b.rating
                } for b in stored_businesses])
            ))
            
            # Prepare response
            response_data = {
                "businesses": [
                    {
                        "id": b.id,
                        "name": b.name,
                        "address": b.address,
                        "latitude": b.latitude,
                        "longitude": b.longitude,
                        "rating": b.rating,
                        "reviewCount": b.review_count,
                        "description": b.description,
                        "priceLevel": b.price_level,
                        "phoneNumber": b.phone_number,
                        "website": b.website,
                        "openingHours": b.opening_hours,
                        "distance": b.distance,
                        "matchStatus": b.match_status,
                        "confidence": b.confidence,
                        "matchReasoning": b.match_reasoning,
                        "lastAnalyzed": b.last_analyzed.isoformat() if b.last_analyzed else None,
                        "createdAt": b.created_at.isoformat()
                    } for b in stored_businesses
                ],
                "query": query,
                "location": user_location or f"{latitude or 37.7749}, {longitude or -122.4194}",
                "totalResults": len(stored_businesses)
            }
            
            verified_count = len([b for b in stored_businesses if b.match_status == 'verified_match'])
            limited_info_count = len([b for b in stored_businesses if b.match_status == 'limited_info'])
            no_match_count = len([b for b in stored_businesses if b.match_status == 'no_match'])
            
            print(f"📤 Final Response: totalResults={len(stored_businesses)}, "
                  f"verifiedMatches={verified_count}, limitedInfo={limited_info_count}, noMatches={no_match_count}")
            
            return response_data
            
        except Exception as error:
            print(f"Search error: {error}")
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Failed to search businesses",
                    "error": str(error)
                }
            )
    
    @app.get("/api/searches/recent")
    async def get_recent_searches(limit: int = 10):
        try:
            searches = await storage.get_recent_searches(limit)
            return [
                {
                    "id": s.id,
                    "query": s.query,
                    "location": s.location,
                    "results": s.results,
                    "createdAt": s.created_at.isoformat()
                } for s in searches
            ]
        except Exception as error:
            print(f"Get recent searches error: {error}")
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Failed to get recent searches",
                    "error": str(error)
                }
            )
    
    @app.get("/api/businesses/{business_id}")
    async def get_business(business_id: str):
        try:
            business = await storage.get_business(business_id)
            
            if not business:
                raise HTTPException(status_code=404, detail={"message": "Business not found"})
            
            return {
                "id": business.id,
                "name": business.name,
                "address": business.address,
                "latitude": business.latitude,
                "longitude": business.longitude,
                "rating": business.rating,
                "reviewCount": business.review_count,
                "description": business.description,
                "priceLevel": business.price_level,
                "phoneNumber": business.phone_number,
                "website": business.website,
                "openingHours": business.opening_hours,
                "distance": business.distance,
                "matchStatus": business.match_status,
                "confidence": business.confidence,
                "matchReasoning": business.match_reasoning,
                "lastAnalyzed": business.last_analyzed.isoformat() if business.last_analyzed else None,
                "createdAt": business.created_at.isoformat()
            }
        except HTTPException:
            raise
        except Exception as error:
            print(f"Get business error: {error}")
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Failed to get business",
                    "error": str(error)
                }
            )
    
    @app.post("/api/geocode/reverse")
    async def reverse_geocode(request: dict):
        try:
            latitude = request.get('latitude')
            longitude = request.get('longitude')
            
            if not latitude or not longitude:
                raise HTTPException(
                    status_code=400,
                    detail={"message": "Latitude and longitude are required"}
                )
            
            address = await maps_service.reverse_geocode(latitude, longitude)
            
            return GeolocationResponse(
                latitude=latitude,
                longitude=longitude,
                address=address
            ).model_dump()
            
        except HTTPException:
            raise
        except Exception as error:
            print(f"Reverse geocoding error: {error}")
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Failed to reverse geocode location",
                    "error": str(error)
                }
            )