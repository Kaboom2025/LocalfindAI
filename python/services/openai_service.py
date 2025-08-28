import os
import json
import asyncio
from typing import List, Optional, Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
from storage import Business
from services.scraper import ScrapingResult, BusinessAnalysisResult
from services.debug_logger import DebugLogger
from dataclasses import dataclass
from googlesearch import search
import time

# DO NOT CHANGE - Use gpt-5-nano-2025-08-07 unless explicitly specified
MODEL_NAME = "gpt-5-nano-2025-08-07" # this is valid. checked with openai

# ============================================================================
# NEW PIPELINE ARCHITECTURE - Core Data Structures
# ============================================================================

@dataclass
class ParsedQuery:
    business_type: str
    criteria: List[str]
    location: str
    original_query: str

@dataclass
class BusinessMatch:
    name: str
    address: str
    phone: Optional[str]
    website: Optional[str]
    confidence_score: float
    evidence: List[str]
    sources: List[str]

# ============================================================================
# PIPELINE COMPONENTS
# ============================================================================

class QueryProcessor:
    def __init__(self, llm_client: OpenAI, debug_logger=None):
        self.llm_client = llm_client
        self.debug_logger = debug_logger
    
    def _emergency_fallback(self, query: str, location: str) -> ParsedQuery:
        """Emergency fallback when AI completely fails - simple noun extraction"""
        words = query.lower().split()
        business_type = "businesses"
        criteria = []
        
        # Look for obvious business type indicators
        for i, word in enumerate(words):
            if word in ['ramen']:
                business_type = "ramen restaurants"
                break
            elif word in ['restaurant', 'restaurants']:
                # Check if preceded by cuisine type
                if i > 0 and words[i-1] in ['chinese', 'italian', 'mexican', 'thai', 'japanese', 'indian']:
                    business_type = f"{words[i-1]} restaurants"
                else:
                    business_type = "restaurants"
                break
            elif word in ['coffee']:
                business_type = "coffee shops"
                break
            elif word in ['pizza']:
                business_type = "pizza restaurants"
                break
            elif word in ['shop', 'shops', 'store', 'stores']:
                if i > 0:
                    business_type = f"{words[i-1]} shops"
                else:
                    business_type = "retail stores"
                break
        
        # Extract obvious criteria words
        criteria_words = ['vegan', 'vegetarian', 'organic', 'gluten-free', 'mushroom', 'oat', 'almond']
        for word in words:
            if word in criteria_words:
                criteria.append(word)
            elif 'broth' in word and len(word) > 5:  # mushroom broth, etc
                for prev_word in words:
                    if prev_word in ['mushroom', 'chicken', 'beef', 'vegetable'] and prev_word not in criteria:
                        criteria.append(f"{prev_word} broth")
        
        return ParsedQuery(business_type, criteria, location, query)
    
    async def parse(self, user_query: str, location: str) -> ParsedQuery:
        """Parse user input and extract business type, criteria, and location"""
        try:
            print(f"🔍 QueryProcessor - Parsing: {user_query}")
            
            messages = [
                {
                    "role": "system",
                    "content": """Extract business search intent from natural language queries.

Key principles:
1. Extract the MOST SPECIFIC business type possible (e.g., "ramen restaurants" not "restaurants")
2. Identify ALL specific criteria mentioned
3. Prioritize specificity - "vegan ramen" should extract "ramen restaurants" as type, not "vegan restaurants"

Return JSON:
{
  "business_type": "most specific business category",
  "criteria": ["all specific requirements"],
  "location": "location or 'near me'"
}

Examples:
- "vegan ramen with mushroom broth" → {"business_type": "ramen restaurants", "criteria": ["vegan", "mushroom broth"]}
- "coffee shops with oat milk" → {"business_type": "coffee shops", "criteria": ["oat milk"]}
- "24 hour diners" → {"business_type": "diners", "criteria": ["24 hour"]}
- "gluten free bakeries" → {"business_type": "bakeries", "criteria": ["gluten free"]}"""
                },
                {
                    "role": "user", 
                    "content": f"Query: '{user_query}' Location: {location}"
                }
            ]
            
            response = await asyncio.to_thread(
                self.llm_client.chat.completions.create,
                model=MODEL_NAME,
                messages=messages,
                response_format={"type": "json_object"}
            )
            
            response_content = response.choices[0].message.content or "{}"
            
            # Log the AI request and response
            if self.debug_logger:
                self.debug_logger.log_ai_request(
                    method="QueryProcessor.parse",
                    model=MODEL_NAME,
                    input_messages=messages,
                    response_content=response_content,
                    response_metadata={
                        "usage": response.usage.dict() if response.usage else {},
                        "finish_reason": response.choices[0].finish_reason
                    }
                )
            
            result = json.loads(response_content)
            
            parsed = ParsedQuery(
                business_type=result.get('business_type', 'businesses'),
                criteria=result.get('criteria', []),
                location=result.get('location', location or 'near me'),
                original_query=user_query
            )
            
            print(f"🔍 QueryProcessor - Parsed: {parsed}")
            return parsed
            
        except Exception as error:
            print(f"QueryProcessor AI error: {error}")
            
            # Log the error if debug logger is available
            if self.debug_logger:
                self.debug_logger.log_ai_request(
                    method="QueryProcessor.parse",
                    model=MODEL_NAME,
                    input_messages=[],
                    response_content="",
                    error=str(error)
                )
            
            # Emergency fallback - simple noun extraction
            fallback_result = self._emergency_fallback(user_query, location)
            
            print(f"🔄 Using emergency fallback: {fallback_result}")
            return fallback_result
    

class SearchStrategyGenerator:
    def generate_strategies(self, parsed_query: ParsedQuery) -> List[str]:
        """Generate targeted search strategies to minimize API calls"""
        strategies = []
        
        # Strategy 1: Most specific - combine business type with ALL criteria
        if parsed_query.criteria:
            combined = f"{parsed_query.business_type} {' '.join(parsed_query.criteria)} {parsed_query.location}"
            strategies.append(combined)
        
        # Strategy 2: Business type + each major criterion individually (only for key criteria)
        important_criteria = []
        for criterion in parsed_query.criteria:
            # Only add individual searches for multi-word or food-specific criteria
            if len(criterion.split()) > 1 or criterion.lower() in ['vegan', 'vegetarian', 'gluten-free', 'organic']:
                important_criteria.append(criterion)
        
        for criterion in important_criteria[:2]:  # Limit to 2 most important
            strategies.append(f"{parsed_query.business_type} {criterion} {parsed_query.location}")
        
        # Strategy 3: Just business type (fallback only)
        strategies.append(f"{parsed_query.business_type} {parsed_query.location}")
        
        # Strategy 4: If location isn't "near me", add ONE "near me" variant (most specific)
        if parsed_query.location != "near me":
            if parsed_query.criteria:
                strategies.append(f"{parsed_query.business_type} {' '.join(parsed_query.criteria)} near me")
            else:
                strategies.append(f"{parsed_query.business_type} near me")
        
        print(f"🎯 Generated {len(strategies)} targeted strategies: {strategies}")
        return strategies

class ContentAggregator:
    def __init__(self):
        pass
    
    async def aggregate_business_content(self, business_name: str, location: str) -> Dict[str, Any]:
        """Gather content from multiple sources about a business"""
        # For now, we'll use the existing scraper service
        # In the future, this can be extended to include:
        # - Yelp reviews, Google reviews, Menu data, etc.
        
        aggregated = {
            'sources': ['existing_scraper'],
            'content_available': False
        }
        
        print(f"📊 ContentAggregator - Aggregating for {business_name} at {location}")
        return aggregated

class BusinessAnalyzer:
    def __init__(self, llm_client: OpenAI, debug_logger=None):
        self.llm_client = llm_client
        self.debug_logger = debug_logger
    
    async def analyze_business(self, business_data: Dict, parsed_query: ParsedQuery) -> Dict:
        """Use LLM to analyze business content and extract relevant information"""
        try:
            # Combine ALL available business data - this is critical for good analysis
            content_pieces = []
            
            # MOST IMPORTANT: Business name (often contains key info like "Halal", cuisine type, etc.)
            if business_data.get('name'):
                content_pieces.append(f"Business name: {business_data['name']}")
            
            # Description from Google Places
            if business_data.get('description'):
                content_pieces.append(f"Description: {business_data['description']}")
            
            # Rating and review info
            if business_data.get('rating'):
                content_pieces.append(f"Rating: {business_data['rating']}/5")
            if business_data.get('review_count'):
                content_pieces.append(f"Review count: {business_data['review_count']} reviews")
            
            # Price level indication
            if business_data.get('price_level'):
                price_desc = {1: "Inexpensive", 2: "Moderate", 3: "Expensive", 4: "Very expensive"}
                content_pieces.append(f"Price level: {price_desc.get(business_data['price_level'], business_data['price_level'])}")
            
            # Contact information
            if business_data.get('phone_number'):
                content_pieces.append(f"Phone: {business_data['phone_number']}")
            if business_data.get('website'):
                content_pieces.append(f"Website: {business_data['website']}")
            
            # Location context
            if business_data.get('address'):
                content_pieces.append(f"Address: {business_data['address']}")
            
            # Operating hours (can indicate if open late, 24-hour, etc.)
            if business_data.get('opening_hours'):
                content_pieces.append(f"Hours: {business_data['opening_hours']}")
            
            # Legacy fields from original implementation
            if business_data.get('snippet') and business_data['snippet'] != business_data.get('description'):
                content_pieces.append(f"Search result: {business_data['snippet']}")
            if business_data.get('website_content'):
                content_pieces.append(f"Website content: {business_data['website_content'][:1000]}")
            if business_data.get('reviews'):
                content_pieces.append(f"Customer reviews: {' '.join(business_data['reviews'][:3])}")
            
            # Add web search results for additional context
            business_name = business_data.get('name', 'Unknown Business')
            business_address = business_data.get('address', 'Unknown Location')
            
            if parsed_query.criteria and business_name != 'Unknown Business':
                try:
                    web_search_results = await perform_web_search(business_name, business_address, parsed_query.criteria, parsed_query.business_type)
                    
                    if web_search_results.get('content_available') and web_search_results.get('snippets'):
                        content_pieces.append("Web search results:")
                        for snippet in web_search_results['snippets']:
                            content_pieces.append(f"- {snippet['source']}: {snippet['content']}")
                        
                        # Log web search results for debugging
                        if self.debug_logger:
                            self.debug_logger.log_web_search(
                                business_name=business_name,
                                search_query=web_search_results.get('search_query', ''),
                                snippets=web_search_results.get('snippets', [])
                            )
                            
                    elif web_search_results.get('error'):
                        print(f"🔍 Web search failed for {business_name}: {web_search_results['error']}")
                        
                except Exception as e:
                    print(f"⚠️  Web search error for {business_name}: {e}")
            
            combined_content = "\n\n".join(content_pieces) if content_pieces else "Limited information available"
            
            # Build criteria matches template safely with proper boolean format
            criteria_template = {}
            if parsed_query.criteria:
                for criteria in parsed_query.criteria:
                    criteria_template[criteria] = {"matches": "true or false (boolean)", "evidence": "specific evidence text"}
            else:
                criteria_template["general"] = {"matches": "true or false (boolean)", "evidence": "specific evidence text"}
            
            analysis_prompt = f"""
            You are an expert business analyst. Be EXTREMELY STRICT in your analysis.
            
            CRITICAL RULES:
            1. If a business shows NO CLEAR EVIDENCE of meeting specific criteria, mark "matches": false
            2. Only mark "matches": true if you find EXPLICIT EVIDENCE in the content
            3. For missing criteria, add strong uncertainty factors
            4. Be conservative - when in doubt, mark as false
            5. If there's no mention of a criterion, that's a FALSE match, not uncertain
            
            USER QUERY: {parsed_query.original_query}
            BUSINESS TYPE NEEDED: {parsed_query.business_type}
            SPECIFIC CRITERIA: {', '.join(parsed_query.criteria) if parsed_query.criteria else 'None specified'}
            
            BUSINESS CONTENT:
            {combined_content}
            
            ANALYSIS GUIDELINES:
            - For each criterion, look for EXPLICIT EVIDENCE from ALL sources (business name, description, menu items, reviews, web search results)
            - Business name is often the strongest indicator (e.g., "Halal" in name, cuisine type in name)
            - Web search results provide additional context - use them to find certification info, menu details, or reviews
            - Mark "matches": true ONLY if you find clear evidence from ANY source
            - Mark "matches": false if no evidence or contradictory evidence from all sources
            - Use boolean values (true/false), NOT strings ("true"/"false")
            
            REQUIRED JSON FORMAT (use actual boolean values):
            {{
                "business_name": "extracted business name",
                "matches_business_type": true,
                "criteria_matches": {{
                    {', '.join([f'"{criteria}": {{"matches": true, "evidence": "specific evidence text"}}' for criteria in (parsed_query.criteria if parsed_query.criteria else ['general'])])}
                }},
                "contact_info": {{
                    "address": "extracted address if available",
                    "phone": "extracted phone if available", 
                    "website": "extracted website if available"
                }},
                "confidence_factors": ["only factors that CLEARLY increase confidence"],
                "uncertainty_factors": ["factors that decrease confidence - include 'No mention of [criterion]' for missing criteria"]
            }}
            
            IMPORTANT: Use boolean true/false values, NOT string "true"/"false" values.
            """
            
            messages = [
                {"role": "system", "content": "You are an expert business analyst. Analyze the provided information and respond with valid JSON only."},
                {"role": "user", "content": analysis_prompt}
            ]
            
            response = await asyncio.to_thread(
                self.llm_client.chat.completions.create,
                model=MODEL_NAME,
                messages=messages,
                response_format={"type": "json_object"}
            )
            
            raw_response = response.choices[0].message.content or "{}"
            
            # Log the AI request and response
            if self.debug_logger:
                self.debug_logger.log_ai_request(
                    method="BusinessAnalyzer.analyze_business",
                    model=MODEL_NAME,
                    input_messages=messages,
                    response_content=raw_response,
                    response_metadata={
                        "usage": response.usage.dict() if response.usage else {},
                        "finish_reason": response.choices[0].finish_reason,
                        "business_name": business_data.get('name', 'Unknown')
                    }
                )
            result = json.loads(raw_response)
            
            # Store raw response for debug logging
            result['_debug_info'] = {
                'raw_ai_response': raw_response,
                'business_name': business_data.get('name', 'Unknown'),
                'analysis_success': True
            }
            
            print(f"🧠 AI Analysis success for {business_data.get('name', 'Unknown')}")
            return result
            
        except json.JSONDecodeError as e:
            print(f"❌ BusinessAnalyzer JSON decode error for {business_data.get('name', 'Unknown')}: {e}")
            
            # Log the error
            if self.debug_logger:
                self.debug_logger.log_ai_request(
                    method="BusinessAnalyzer.analyze_business",
                    model=MODEL_NAME,
                    input_messages=[],
                    response_content="",
                    error=f"JSON decode error: {str(e)}"
                )
            
            return self._fallback_analysis(business_data, parsed_query)
        except Exception as error:
            print(f"❌ BusinessAnalyzer error for {business_data.get('name', 'Unknown')}: {error}")
            
            # Log the error
            if self.debug_logger:
                self.debug_logger.log_ai_request(
                    method="BusinessAnalyzer.analyze_business",
                    model=MODEL_NAME,
                    input_messages=[],
                    response_content="",
                    error=str(error)
                )
            
            return self._fallback_analysis(business_data, parsed_query)
    
    def _fallback_analysis(self, business_data: Dict, parsed_query: ParsedQuery) -> Dict:
        """Fallback analysis when LLM fails - more optimistic approach"""
        # Build criteria matches with some optimism
        criteria_matches = {}
        if parsed_query.criteria:
            for criteria in parsed_query.criteria:
                # Set to uncertain rather than false - let confidence scorer decide
                criteria_matches[criteria] = {"matches": None, "evidence": "Unable to analyze - insufficient data"}
        else:
            criteria_matches["general"] = {"matches": None, "evidence": "Unable to analyze - insufficient data"}
            
        return {
            "business_name": business_data.get('name', 'Unknown'),
            "matches_business_type": True,  # Conservative assumption - business was found via search
            "criteria_matches": criteria_matches,
            "contact_info": {
                "address": business_data.get('address'),
                "phone": business_data.get('phone'),
                "website": business_data.get('website')
            },
            "confidence_factors": ["Found via relevant search"],
            "uncertainty_factors": ["Analysis failed", "Limited information available"]
        }

class ConfidenceScorer:
    def calculate_confidence(self, analysis: Dict, parsed_query: ParsedQuery) -> float:
        """Calculate confidence score based on evidence strength"""
        base_score = 0.0
        
        # Business type match (required)
        if not analysis.get('matches_business_type', False):
            return 0.0
        
        base_score += 0.2  # Reduced base points - requires criteria match for high score
        
        # Strict criteria matching with heavy penalties for misses
        criteria_matches = analysis.get('criteria_matches', {})
        total_criteria = len(parsed_query.criteria) if parsed_query.criteria else 1
        matched_criteria = 0
        uncertain_criteria = 0
        failed_criteria = 0
        
        for match in criteria_matches.values():
            match_status = match.get('matches')
            # Handle both boolean and string responses from AI
            if match_status is True or match_status == "true":
                matched_criteria += 1
            elif match_status is False or match_status == "false":
                failed_criteria += 1
            else:  # None, null, or other uncertain values
                uncertain_criteria += 1
        
        if total_criteria > 0:
            # Heavy penalty for failed criteria, small credit for uncertain
            match_ratio = matched_criteria / total_criteria
            uncertain_ratio = uncertain_criteria / total_criteria
            fail_ratio = failed_criteria / total_criteria
            
            # Calculate criteria score with penalties
            criteria_score = (match_ratio * 0.6) + (uncertain_ratio * 0.1) - (fail_ratio * 0.3)
            base_score += criteria_score
        
        # Confidence factors (evidence quality)
        confidence_factors = analysis.get('confidence_factors', [])
        base_score += min(len(confidence_factors) * 0.05, 0.15)
        
        # Heavy uncertainty penalties
        uncertainty_factors = analysis.get('uncertainty_factors', [])
        base_score -= min(len(uncertainty_factors) * 0.05, 0.2)
        
        # Specific penalty for complete criteria mismatch
        if total_criteria > 1 and matched_criteria == 0:
            base_score -= 0.2  # Heavy penalty for no criteria matches
        
        # Source diversity bonus (placeholder for future)
        # if len(analysis.get('sources', [])) > 2:
        #     base_score += 0.05
        
        final_score = max(0.0, min(1.0, base_score))
        print(f"📊 Confidence calculation: matched={matched_criteria}/{total_criteria}, uncertain={uncertain_criteria}, failed={failed_criteria}, score={final_score:.3f}")
        return final_score
    
    def score_and_rank(self, businesses: List[Dict], parsed_query: ParsedQuery) -> List[BusinessMatch]:
        """Score all businesses and return ranked results"""
        scored_businesses = []
        
        for business in businesses:
            confidence = self.calculate_confidence(business['analysis'], parsed_query)
            print(f"🎯 Confidence Score: {business['analysis'].get('business_name', 'Unknown')} = {confidence:.3f}")
            
            if confidence >= 0.15:  # Minimum threshold (lowered for better results)
                # Extract evidence from analysis
                evidence = []
                for criteria, match_info in business['analysis'].get('criteria_matches', {}).items():
                    if match_info.get('matches'):
                        evidence.append(f"{criteria}: {match_info.get('evidence', 'Evidence found')}")
                
                confidence_factors = business['analysis'].get('confidence_factors', [])
                evidence.extend(confidence_factors)
                
                # Ensure name is never None
                business_name = business['analysis'].get('business_name') or business.get('name') or 'Unknown Business'
                
                match = BusinessMatch(
                    name=business_name,
                    address=business['analysis'].get('contact_info', {}).get('address') or business.get('address'),
                    phone=business['analysis'].get('contact_info', {}).get('phone') or business.get('phone'),
                    website=business['analysis'].get('contact_info', {}).get('website') or business.get('website'),
                    confidence_score=confidence,
                    evidence=evidence,
                    sources=business.get('sources', [])
                )
                scored_businesses.append(match)
        
        # Sort by confidence score (descending)
        return sorted(scored_businesses, key=lambda x: x.confidence_score, reverse=True)

# ============================================================================
# MAIN QUERY HANDLER
# ============================================================================

class QueryHandler:
    def __init__(self, llm_client: OpenAI):
        self.llm_client = llm_client
        self.query_processor = QueryProcessor(llm_client)
        self.search_generator = SearchStrategyGenerator()
        self.content_aggregator = ContentAggregator()
        self.business_analyzer = BusinessAnalyzer(llm_client)
        self.confidence_scorer = ConfidenceScorer()
        self.debug_logger = None
    
    async def handle_query(self, user_query: str, location: str = None, latitude: float = None, longitude: float = None) -> List[BusinessMatch]:
        """Main pipeline orchestrator"""
        try:
            print(f"🚀 QueryHandler - Starting pipeline for: {user_query}")
            
            # Initialize debug logging for this session
            session_id = DebugLogger.create_session_id(user_query)
            self.debug_logger = DebugLogger(session_id, user_query)
            
            # Set up debug logger for components
            self.query_processor.debug_logger = self.debug_logger
            self.business_analyzer.debug_logger = self.debug_logger
            
            # Set global debug logger for legacy functions
            global _current_debug_logger
            _current_debug_logger = self.debug_logger
            
            # Parse the query
            parsed = await self.query_processor.parse(user_query, location)
            
            # Generate search strategies
            search_queries = self.search_generator.generate_strategies(parsed)
            
            # Execute searches with location coordinates
            search_results = await self._execute_searches(search_queries, latitude, longitude)
            
            # Extract unique businesses
            businesses = self._extract_unique_businesses(search_results)
            
            # PRE-FILTER before expensive AI analysis
            filtered_businesses = self._pre_filter_businesses(businesses, parsed)
            
            # Only analyze remaining businesses
            analyzed_businesses = await self._analyze_businesses(filtered_businesses, parsed)
            
            # Score and rank results
            ranked_results = self.confidence_scorer.score_and_rank(analyzed_businesses, parsed)
            
            # Store debug info for external access
            self.last_debug_info = {
                'total_found': len(businesses),
                'filtered_count': len(filtered_businesses),
                'final_matches': len(ranked_results),
                'ai_responses': getattr(self, 'debug_ai_responses', [])
            }
            
            # Save debug log for this session
            self.debug_logger.save_session_log()
            
            print(f"🎯 Pipeline complete: {len(businesses)} found → {len(filtered_businesses)} filtered → {len(ranked_results)} final matches")
            return ranked_results
            
        except Exception as error:
            print(f"QueryHandler pipeline error: {error}")
            
            # Save debug log even if there's an error
            if self.debug_logger:
                self.debug_logger.save_session_log()
                
            return []
        finally:
            # Clean up global debug logger
            _current_debug_logger = None
    
    async def _execute_searches(self, queries: List[str], latitude: float = None, longitude: float = None) -> List[Dict]:
        """Execute searches concurrently using Google Places API"""
        from services.maps import maps_service
        
        print(f"🔍 Executing {len(queries)} search strategies...")
        
        # Get location for search (use provided coordinates or default to San Francisco)
        search_lat = latitude or 37.7749
        search_lng = longitude or -122.4194
        
        # Execute searches with rate limiting
        all_results = []
        for i, query in enumerate(queries):
            if i > 0:
                await asyncio.sleep(0.5)  # Rate limiting between searches
            
            try:
                print(f"   🔎 Strategy {i+1}: '{query}'")
                # Use Google Places API for actual search
                businesses = await maps_service.search_places(
                    query,
                    search_lat,
                    search_lng,
                    15 * 1609  # 15 miles in meters
                )
                
                # Transform businesses to search result format
                items = []
                for business in businesses:
                    items.append({
                        'name': business.name,
                        'address': business.address,
                        'latitude': business.latitude,
                        'longitude': business.longitude,
                        'rating': business.rating,
                        'review_count': business.review_count,
                        'description': business.description,
                        'price_level': business.price_level,
                        'phone_number': business.phone_number,
                        'website': business.website,
                        'opening_hours': business.opening_hours,
                        'distance': business.distance,
                        'snippet': business.description
                    })
                
                all_results.append({
                    'query': query,
                    'items': items,
                    'count': len(items)
                })
                
                print(f"     ✅ Found {len(items)} results")
                
            except Exception as error:
                print(f"     ❌ Search failed for '{query}': {error}")
                all_results.append({
                    'query': query,
                    'items': [],
                    'count': 0,
                    'error': str(error)
                })
        
        total_items = sum(len(result['items']) for result in all_results)
        print(f"🔍 Search complete: {total_items} total results from {len(queries)} strategies")
        
        return all_results
    
    def _extract_unique_businesses(self, search_results: List[Dict]) -> List[Dict]:
        """Extract and deduplicate businesses from search results"""
        businesses = []
        seen_names = set()
        
        for result in search_results:
            for item in result.get('items', []):
                business_name = item.get('name', '').lower()
                if business_name and business_name not in seen_names:
                    seen_names.add(business_name)
                    businesses.append(item)
        
        print(f"📋 Extracted {len(businesses)} unique businesses")
        return businesses
    
    def _pre_filter_businesses(self, businesses: List[Dict], parsed: ParsedQuery) -> List[Dict]:
        """Filter businesses using simple heuristics before expensive AI analysis"""
        if not businesses:
            return businesses
        
        filtered = []
        business_type_keywords = self._extract_business_type_keywords(parsed.business_type)
        
        for business in businesses:
            name_lower = (business.get('name', '') or '').lower()
            desc_lower = (business.get('description', '') or '').lower()
            combined_text = f"{name_lower} {desc_lower}"
            
            # For specific business types, require type match
            if 'ramen' in parsed.business_type.lower():
                if not any(word in combined_text for word in ['ramen', 'noodle', 'japanese', 'asian', 'udon', 'pho']):
                    continue
            elif 'coffee' in parsed.business_type.lower():
                if not any(word in combined_text for word in ['coffee', 'cafe', 'espresso', 'latte', 'cappuccino']):
                    continue
            elif 'pizza' in parsed.business_type.lower():
                if not any(word in combined_text for word in ['pizza', 'pizzeria', 'italian']):
                    continue
            elif 'bakery' in parsed.business_type.lower() or 'bakeries' in parsed.business_type.lower():
                if not any(word in combined_text for word in ['bakery', 'bread', 'pastry', 'cake', 'muffin']):
                    continue
            
            # For general restaurants, be more permissive but still filter obvious non-matches
            elif 'restaurant' in parsed.business_type.lower():
                # Skip obvious non-restaurants
                if any(word in combined_text for word in ['bank', 'pharmacy', 'gas station', 'hotel', 'store', 'shop', 'salon']):
                    continue
            
            filtered.append(business)
        
        print(f"🔽 Pre-filter: {len(businesses)} → {len(filtered)} businesses (removed {len(businesses) - len(filtered)} obvious mismatches)")
        return filtered
    
    def _extract_business_type_keywords(self, business_type: str) -> List[str]:
        """Extract keywords from business type for filtering"""
        words = business_type.lower().split()
        keywords = words[:]
        
        # Add variations
        if 'restaurants' in words or 'restaurant' in words:
            keywords.extend(['restaurant', 'restaurants', 'dining', 'eatery', 'food'])
        if 'shops' in words or 'shop' in words:
            keywords.extend(['shop', 'shops', 'store', 'stores'])
        if 'coffee' in words:
            keywords.extend(['coffee', 'cafe', 'espresso'])
        if 'ramen' in words:
            keywords.extend(['ramen', 'noodle', 'japanese'])
        
        return keywords
    
    async def _analyze_businesses(self, businesses: List[Dict], parsed: ParsedQuery) -> List[Dict]:
        """Analyze each business concurrently"""
        if not businesses:
            return []
        
        print(f"🧠 Analyzing {len(businesses)} businesses...")
        
        # Store all AI responses for debug logging
        self.debug_ai_responses = []
        
        # Create analysis tasks
        tasks = []
        for business in businesses:
            task = self._analyze_single_business(business, parsed)
            tasks.append(task)
        
        # Execute analyses concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        analyzed_businesses = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"Analysis failed for business {i}: {result}")
                # Add business with failed analysis
                analyzed_businesses.append({
                    **businesses[i],
                    'analysis': self.business_analyzer._fallback_analysis(businesses[i], parsed),
                    'sources': ['fallback']
                })
            else:
                # Extract debug info from analysis
                if 'analysis' in result and '_debug_info' in result['analysis']:
                    self.debug_ai_responses.append(result['analysis']['_debug_info'])
                analyzed_businesses.append(result)
        
        return analyzed_businesses
    
    async def _analyze_single_business(self, business: Dict, parsed: ParsedQuery) -> Dict:
        """Analyze a single business"""
        analysis = await self.business_analyzer.analyze_business(business, parsed)
        return {
            **business,
            'analysis': analysis,
            'sources': ['business_analyzer']
        }

# ============================================================================
# LEGACY COMPATIBILITY LAYER
# ============================================================================

# Keep the original dataclass for backward compatibility
@dataclass
class ProcessedQuery:
    business_type: str
    criteria: List[str]
    location: str
    search_radius: int

def get_openai_client() -> OpenAI:
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise ValueError('OpenAI API key not found. Please set OPENAI_API_KEY in .env file')
    return OpenAI(api_key=api_key)

# ============================================================================
# WEB SEARCH FUNCTIONALITY
# ============================================================================

async def generate_search_query(business_name: str, location: str, criteria: List[str], business_type: str = "business") -> str:
    """Use AI to generate targeted web search query for business analysis"""
    try:
        print(f"🔍 [WEB_SEARCH_DEBUG] Starting query generation for business: '{business_name}', criteria: {criteria}")
        client = get_openai_client()
        
        messages = [
            {
                "role": "system",
                "content": f"""Create a Google search query to find specific information about a business.

You need to create a search query that will help find whether "{business_name}" offers or specializes in: {', '.join(criteria) if criteria else 'general services'}

Examples:
- Business: "Joe's Pizza", Criteria: "vegan options" → "Joe's Pizza vegan menu options"
- Business: "Green Thumb Nursery", Criteria: "bonsai trees" → "Green Thumb Nursery bonsai trees selection"
- Business: "Metro Coffee", Criteria: "oat milk" → "Metro Coffee oat milk latte menu"

Create a similar search query for the given business and criteria. Return only the search query."""
            },
            {
                "role": "user", 
                "content": f"Business: {business_name}\nCriteria: {', '.join(criteria) if criteria else 'services'}"
            }
        ]
        
        print(f"🔍 [WEB_SEARCH_DEBUG] Sending OpenAI request with {len(messages)} messages")
        print(f"🔍 [WEB_SEARCH_DEBUG] User message content: '{messages[1]['content']}'")
        
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=MODEL_NAME,
            messages=messages,
            max_completion_tokens=100
        )

        raw_content = response.choices[0].message.content
        print(f"🔍 [WEB_SEARCH_DEBUG] Raw OpenAI response content: '{raw_content}' (type: {type(raw_content)})")
        
        if raw_content is None:
            print(f"⚠️  [WEB_SEARCH_DEBUG] OpenAI returned None content for {business_name}")
            raise ValueError("OpenAI returned None content")
        
        search_query = raw_content.strip()
        query_length = len(search_query)
        print(f"🔍 [WEB_SEARCH_DEBUG] Final search query for {business_name}: '{search_query}' (length: {query_length})")
        
        if query_length == 0:
            print(f"⚠️  [WEB_SEARCH_DEBUG] Empty search query after strip for {business_name}, trying direct approach")
            # Try a more direct approach for empty responses
            criteria_text = ' '.join(criteria) if criteria else 'information'
            direct_query = f'"{business_name}" {criteria_text}'
            print(f"🔍 [WEB_SEARCH_DEBUG] Using direct query approach: '{direct_query}'")
            return direct_query
        
        return search_query
        
    except Exception as e:
        print(f"⚠️  [WEB_SEARCH_DEBUG] Exception in generate_search_query for {business_name}: {type(e).__name__}: {e}")
        # Enhanced fallback query with quotes for exact business name matching
        criteria_text = ' '.join(criteria) if criteria else 'information'
        fallback_query = f'"{business_name}" {criteria_text}'.strip()
        print(f"🔄 [WEB_SEARCH_DEBUG] Using enhanced fallback query: '{fallback_query}' (length: {len(fallback_query)})")
        
        if len(fallback_query) == 0:
            print(f"⚠️  [WEB_SEARCH_DEBUG] Even fallback query is empty! business_name='{business_name}', criteria='{criteria_text}'")
            fallback_query = f'"{business_name}"' if business_name else "business search"
        
        return fallback_query

async def perform_web_search(business_name: str, location: str, criteria: List[str], business_type: str = "business") -> Dict[str, Any]:
    """Perform web search and return structured snippet data"""
    try:
        print(f"🌐 [WEB_SEARCH_DEBUG] Starting web search for business: '{business_name}'")
        
        # Generate targeted search query
        search_query = await generate_search_query(business_name, location, criteria, business_type)
        
        print(f"🌐 [WEB_SEARCH_DEBUG] Using search query: '{search_query}' for business: {business_name}")
        
        if not search_query or len(search_query.strip()) == 0:
            print(f"⚠️  [WEB_SEARCH_DEBUG] Empty search query received for {business_name}")
            raise ValueError("Empty search query")
        
        # Perform Google search (limit to top 5 results)
        print(f"🌐 [WEB_SEARCH_DEBUG] Calling googlesearch.search() with query: '{search_query}', num_results=5, advanced=True")
        
        try:
            search_results = search(search_query, num_results=5, advanced=True)
            search_results_list = list(search_results)
            print(f"🌐 [WEB_SEARCH_DEBUG] googlesearch returned {len(search_results_list)} results for '{business_name}'")
        except Exception as search_exception:
            print(f"⚠️  [WEB_SEARCH_DEBUG] googlesearch.search() failed for '{business_name}': {type(search_exception).__name__}: {search_exception}")
            raise search_exception
        
        # Extract snippets with detailed logging
        snippets = []
        print(f"🌐 [WEB_SEARCH_DEBUG] Processing {len(search_results_list)} search results for '{business_name}':")
        
        for i, result in enumerate(search_results_list):
            print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] type: {type(result)}")
            print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] has description attr: {hasattr(result, 'description')}")
            
            if hasattr(result, 'description'):
                desc_value = result.description
                desc_type = type(desc_value)
                desc_length = len(desc_value) if desc_value else 0
                print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] description: '{desc_value}' (type: {desc_type}, length: {desc_length})")
                
                if desc_value:
                    title_value = getattr(result, 'title', None) or f'Result {i+1}'
                    url_value = getattr(result, 'url', '') if hasattr(result, 'url') else ''
                    
                    snippet_data = {
                        'source': title_value,
                        'content': desc_value,
                        'url': url_value
                    }
                    snippets.append(snippet_data)
                    print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] ADDED as snippet: source='{title_value}', url='{url_value}'")
                else:
                    print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] SKIPPED: description is falsy")
            else:
                print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] SKIPPED: no description attribute")
                print(f"🌐 [WEB_SEARCH_DEBUG]   Result [{i}] available attributes: {dir(result)}")
        
        final_snippet_count = len(snippets)
        print(f"📄 [WEB_SEARCH_DEBUG] Final snippet count for '{business_name}': {final_snippet_count}")
        
        if final_snippet_count == 0:
            print(f"⚠️  [WEB_SEARCH_DEBUG] ZERO SNIPPETS extracted for '{business_name}' from {len(search_results_list)} search results")
            print(f"⚠️  [WEB_SEARCH_DEBUG] Search query was: '{search_query}'")
            print(f"⚠️  [WEB_SEARCH_DEBUG] This indicates an issue with result processing or search result format")
        
        return {
            'search_query': search_query,
            'snippets': snippets,
            'content_available': final_snippet_count > 0
        }
        
    except Exception as e:
        print(f"⚠️  [WEB_SEARCH_DEBUG] Web search exception for '{business_name}': {type(e).__name__}: {e}")
        print(f"⚠️  [WEB_SEARCH_DEBUG] Full traceback for '{business_name}':")
        import traceback
        traceback.print_exc()
        
        fallback_query = f"{business_name} {' '.join(criteria)}" if criteria else business_name
        return {
            'search_query': fallback_query,
            'snippets': [],
            'content_available': False,
            'error': str(e)
        }

# Initialize global components
_openai_client = get_openai_client()
_query_handler = QueryHandler(_openai_client)
_current_debug_logger = None  # Global debug logger for legacy functions

# ============================================================================
# HELPER FUNCTIONS FOR DEBUG LOGGING
# ============================================================================

def set_debug_logger_for_query(user_query: str):
    """Initialize debug logging for legacy function calls"""
    global _current_debug_logger
    session_id = DebugLogger.create_session_id(user_query)
    _current_debug_logger = DebugLogger(session_id, user_query)
    return _current_debug_logger

def save_and_clear_debug_logger():
    """Save and clear the current debug logger"""
    global _current_debug_logger
    if _current_debug_logger:
        _current_debug_logger.save_session_log()
        _current_debug_logger = None

# ============================================================================
# LEGACY FUNCTIONS (Maintained for backward compatibility)
# ============================================================================

async def extract_business_type(query: str) -> str:
    """Legacy wrapper around new pipeline"""
    try:
        parsed = await _query_handler.query_processor.parse(query, "near me")
        return parsed.business_type
    except Exception as error:
        print(f"Legacy extract_business_type error: {error}")
        return "businesses"

async def analyze_business_with_scraped_content(
    business: Business,
    scraping_result: ScrapingResult,
    original_query: str,
    criteria: List[str]
) -> BusinessAnalysisResult:
    """Legacy function maintained for existing integrations"""
    try:
        print(f"🧠 AI Analysis - {business.name}: {original_query}, {criteria}, has_content: {scraping_result.success and len(scraping_result.content) > 0}")
        
        if not scraping_result.success or not scraping_result.content:
            return await analyze_business_with_inference(business, original_query, criteria)
        
        client = get_openai_client()
        
        messages = [
            {
                "role": "system",
                "content": f"""You are an expert business analyst. Analyze scraped website content to determine if a business meets specific search criteria.

Original search query: "{original_query}"
Search criteria: {', '.join(criteria)}

Business: {business.name}
Location: {business.address}
Website content: {scraping_result.content}

Carefully analyze the website content and determine:
1. Does this business actually offer what the user is looking for?
2. How confident are you in this assessment?
3. What specific evidence supports your conclusion?

Consider domain knowledge (e.g., for bonsai: juniper, maple, pine, ficus are common species).

Respond with JSON in this format:
{{
  "matchStatus": "verified_match" | "no_match" | "limited_info",
  "confidence": 0-100,
  "reasoning": "Clear explanation of why this business does/doesn't match, citing specific evidence from the content"
}}"""
            },
            {
                "role": "user",
                "content": "Analyze this business for the search criteria."
            }
        ]
        
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=MODEL_NAME,
            messages=messages,
            response_format={"type": "json_object"}
        )
        
        response_content = response.choices[0].message.content or "{}"
        
        # Log the AI request and response
        global _current_debug_logger
        if _current_debug_logger:
            _current_debug_logger.log_ai_request(
                method="analyze_business_with_scraped_content",
                model=MODEL_NAME,
                input_messages=messages,
                response_content=response_content,
                response_metadata={
                    "usage": response.usage.dict() if response.usage else {},
                    "finish_reason": response.choices[0].finish_reason,
                    "business_name": business.name
                }
            )
        
        result = json.loads(response_content)
        
        return BusinessAnalysisResult(
            business_id=business.id,
            match_status=result.get('matchStatus', 'limited_info'),
            confidence=max(0, min(result.get('confidence', 0), 100)),
            reasoning=result.get('reasoning', 'Analysis completed based on website content'),
            scraped_content=scraping_result.content[:500],  # Store snippet for reference
            analysis_method='website_scraping'
        )
        
    except Exception as error:
        print(f"OpenAI analysis error for {business.name}: {error}")
        return BusinessAnalysisResult(
            business_id=business.id,
            match_status='limited_info',
            confidence=0,
            reasoning='AI analysis failed - unable to determine match',
            analysis_method='website_scraping'
        )

async def analyze_business_with_inference(
    business: Business,
    original_query: str,
    criteria: List[str]
) -> BusinessAnalysisResult:
    """Legacy function maintained for existing integrations"""
    try:
        print(f"🤔 AI Inference - {business.name}: {criteria}")
        
        client = get_openai_client()
        
        messages = [
            {
                "role": "system",
                "content": f"""You are making an educated inference about whether a business might meet search criteria based on limited information.

Original search: "{original_query}"
Criteria: {', '.join(criteria)}

Business Information:
- Name: {business.name}
- Address: {business.address}
- Description: {business.description or 'No description available'}
- Rating: {business.rating or 'No rating'}

Use your knowledge about business types and common offerings to make a reasonable inference.
Be conservative - only mark as "verified_match" if you're very confident based on the business name/type.
Most should be "limited_info" with moderate confidence.

Respond with JSON:
{{
  "matchStatus": "verified_match" | "no_match" | "limited_info",
  "confidence": 0-100,
  "reasoning": "Explanation based on business name, type, and general knowledge"
}}"""
            },
            {
                "role": "user",
                "content": "Make an educated inference about this business."
            }
        ]
        
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=MODEL_NAME,
            messages=messages,
            response_format={"type": "json_object"}
        )
        
        response_content = response.choices[0].message.content or "{}"
        
        # Log the AI request and response
        global _current_debug_logger
        if _current_debug_logger:
            _current_debug_logger.log_ai_request(
                method="analyze_business_with_inference",
                model=MODEL_NAME,
                input_messages=messages,
                response_content=response_content,
                response_metadata={
                    "usage": response.usage.dict() if response.usage else {},
                    "finish_reason": response.choices[0].finish_reason,
                    "business_name": business.name
                }
            )
        
        result = json.loads(response_content)
        
        return BusinessAnalysisResult(
            business_id=business.id,
            match_status=result.get('matchStatus', 'limited_info'),
            confidence=max(0, min(result.get('confidence', 30), 100)),
            reasoning=result.get('reasoning', 'Inference based on business name and type'),
            analysis_method='ai_inference'
        )
        
    except Exception as error:
        print(f"AI inference error for {business.name}: {error}")
        return BusinessAnalysisResult(
            business_id=business.id,
            match_status='limited_info',
            confidence=20,
            reasoning='Unable to analyze - limited information available',
            analysis_method='ai_inference'
        )

async def analyze_multiple_businesses(
    businesses: List[Business],
    scraping_results: List[ScrapingResult],
    original_query: str,
    criteria: List[str]
) -> List[BusinessAnalysisResult]:
    """Legacy function maintained for existing integrations"""
    print(f"🧠 Starting AI analysis of {len(businesses)} businesses...")
    
    analysis_results = []
    for business in businesses:
        scraping_result = None
        for result in scraping_results:
            if result.business_id == business.id:
                scraping_result = result
                break
        
        if scraping_result:
            result = await analyze_business_with_scraped_content(business, scraping_result, original_query, criteria)
        else:
            result = await analyze_business_with_inference(business, original_query, criteria)
        
        analysis_results.append(result)
    
    match_count = len([r for r in analysis_results if r.match_status == 'verified_match'])
    print(f"🧠 Analysis complete: {match_count} verified matches out of {len(businesses)} businesses")
    
    return analysis_results

async def filter_businesses_with_ai(
    businesses: List[Business],
    original_query: str,
    criteria: List[str]
) -> List[Business]:
    """Legacy function maintained for existing integrations"""
    try:
        print(f"🤖 AI Query - Filter Businesses (Legacy): {original_query}, {criteria}, business_count: {len(businesses)}")
        
        business_list = "\n".join([
            f"{i + 1}. {b.name} - {b.address} - {b.description or 'No description'}"
            for i, b in enumerate(businesses)
        ])
        
        client = get_openai_client()
        
        messages = [
            {
                "role": "system",
                "content": f"""You are filtering a list of businesses based on search criteria.

Original search: "{original_query}"
Criteria: {', '.join(criteria)}

Review each business and determine if it likely matches the search criteria. Consider:
- Business name keywords
- Business type/description
- Reasonable assumptions about what they might offer

Return a JSON object with "matches" array containing the numbers (1-based index) of businesses that likely match the criteria.

Format: {{"matches": [1, 3, 5, 7]}}

If no specific criteria or all seem relevant, return all businesses."""
            },
            {
                "role": "user",
                "content": f"Filter these businesses:\n\n{business_list}"
            }
        ]
        
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=MODEL_NAME,
            messages=messages,
            response_format={"type": "json_object"}
        )
        
        response_content = response.choices[0].message.content or "{}"
        
        # Log the AI request and response
        global _current_debug_logger
        if _current_debug_logger:
            _current_debug_logger.log_ai_request(
                method="filter_businesses_with_ai",
                model=MODEL_NAME,
                input_messages=messages,
                response_content=response_content,
                response_metadata={
                    "usage": response.usage.dict() if response.usage else {},
                    "finish_reason": response.choices[0].finish_reason,
                    "business_count": len(businesses)
                }
            )
        
        result = json.loads(response_content)
        match_indices = result.get('matches', []) if isinstance(result.get('matches'), list) else []
        
        print(f"🤖 AI Response - Filtered matches: {match_indices}")
        
        filtered_businesses = []
        for index in match_indices:
            if 1 <= index <= len(businesses):
                filtered_businesses.append(businesses[index - 1])
        
        return filtered_businesses if filtered_businesses else businesses
        
    except Exception as error:
        print(f"OpenAI business filtering error: {error}")
        return businesses

async def process_natural_language_query(
    query: str,
    user_location: Optional[str] = None
) -> ProcessedQuery:
    """Legacy function maintained for existing integrations"""
    try:
        parsed = await _query_handler.query_processor.parse(query, user_location)
        return ProcessedQuery(
            business_type=parsed.business_type,
            criteria=parsed.criteria,
            location=parsed.location,
            search_radius=5  # Default radius
        )
    except Exception as error:
        print(f"Legacy process_natural_language_query error: {error}")
        return ProcessedQuery(
            business_type="businesses",
            criteria=[],
            location=user_location or "near me",
            search_radius=5
        )

async def generate_business_search_query(processed_query: ProcessedQuery) -> str:
    """Legacy function maintained for existing integrations"""
    search_query = processed_query.business_type
    
    if processed_query.criteria:
        search_query += " " + " ".join(processed_query.criteria)
    
    if processed_query.location and processed_query.location != "near me":
        search_query += " in " + processed_query.location
    
    return search_query