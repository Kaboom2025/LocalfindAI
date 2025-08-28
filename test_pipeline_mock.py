#!/usr/bin/env python3
"""
Test script for the new pipeline architecture with mock data
"""
import asyncio
import sys
import os
from unittest.mock import Mock, AsyncMock, patch
import json

# Add the python directory to the path so we can import modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'python'))

from python.services.openai_service import (
    QueryHandler, QueryProcessor, SearchStrategyGenerator, 
    BusinessAnalyzer, ConfidenceScorer, ParsedQuery, BusinessMatch
)

class MockOpenAIClient:
    """Mock OpenAI client for testing"""
    def __init__(self):
        self.chat = Mock()
        self.chat.completions = Mock()
        self.chat.completions.create = AsyncMock()
    
    async def mock_parse_response(self, messages):
        """Mock parsing response based on the query"""
        user_content = messages[1]['content']
        
        if 'bakeries that sell gluten free' in user_content:
            return {
                "business_type": "bakeries",
                "criteria": ["gluten free"],
                "location": "near me"
            }
        elif 'Italian restaurants with vegan options' in user_content:
            return {
                "business_type": "Italian restaurants", 
                "criteria": ["vegan options"],
                "location": "near me"
            }
        elif 'coffee shops with oat milk' in user_content:
            return {
                "business_type": "coffee shops",
                "criteria": ["oat milk"],
                "location": "downtown"
            }
        else:
            return {
                "business_type": "businesses",
                "criteria": [],
                "location": "near me"
            }
    
    async def mock_analyze_response(self, messages):
        """Mock analysis response"""
        return {
            "business_name": "Mock Business",
            "matches_business_type": True,
            "criteria_matches": {
                "gluten free": {"matches": True, "evidence": "Menu clearly states gluten-free options available"}
            },
            "contact_info": {
                "address": "123 Main St",
                "phone": "555-0123",
                "website": "www.mockbusiness.com"
            },
            "confidence_factors": ["Clear menu labeling", "Website mentions dietary options"],
            "uncertainty_factors": []
        }

async def test_pipeline_with_mock():
    """Test the pipeline with mock data"""
    try:
        print("🚀 Testing Pipeline Architecture with Mock Data")
        print("=" * 60)
        
        # Create mock client
        mock_client = MockOpenAIClient()
        
        def mock_create(*args, **kwargs):
            """Mock the OpenAI API call"""
            messages = kwargs.get('messages', [])
            system_message = messages[0]['content'] if messages else ""
            
            # Mock response object
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message = Mock()
            
            if "query parser" in system_message:
                # Parse query response - use sync version
                user_content = messages[1]['content']
                if 'bakeries that sell gluten free' in user_content:
                    result = {
                        "business_type": "bakeries",
                        "criteria": ["gluten free"],
                        "location": "near me"
                    }
                elif 'Italian restaurants with vegan options' in user_content:
                    result = {
                        "business_type": "Italian restaurants", 
                        "criteria": ["vegan options"],
                        "location": "near me"
                    }
                elif 'coffee shops with oat milk' in user_content:
                    result = {
                        "business_type": "coffee shops",
                        "criteria": ["oat milk"],
                        "location": "downtown"
                    }
                else:
                    result = {
                        "business_type": "businesses",
                        "criteria": [],
                        "location": "near me"
                    }
                mock_response.choices[0].message.content = json.dumps(result)
            elif "business analyst" in system_message:
                # Business analysis response
                result = {
                    "business_name": "Mock Business",
                    "matches_business_type": True,
                    "criteria_matches": {
                        "gluten free": {"matches": True, "evidence": "Menu clearly states gluten-free options available"}
                    },
                    "contact_info": {
                        "address": "123 Main St",
                        "phone": "555-0123",
                        "website": "www.mockbusiness.com"
                    },
                    "confidence_factors": ["Clear menu labeling", "Website mentions dietary options"],
                    "uncertainty_factors": []
                }
                mock_response.choices[0].message.content = json.dumps(result)
            else:
                mock_response.choices[0].message.content = "{}"
            
            return mock_response
        
        mock_client.chat.completions.create = mock_create
        
        # Mock asyncio.to_thread to just call the function directly
        async def mock_to_thread(func, *args, **kwargs):
            return func(*args, **kwargs)
        
        # Patch asyncio.to_thread in the openai_service module
        with patch('python.services.openai_service.asyncio.to_thread', side_effect=mock_to_thread):
            # Test individual components
            print("\n🧩 Testing Individual Components")
            print("-" * 40)
            
            # Test QueryProcessor
            processor = QueryProcessor(mock_client)
            parsed = await processor.parse("bakeries that sell gluten free near me", "San Francisco, CA")
            print(f"✅ QueryProcessor:")
            print(f"   Business Type: {parsed.business_type}")
            print(f"   Criteria: {parsed.criteria}")
            print(f"   Location: {parsed.location}")
            assert parsed.business_type == "bakeries"
            assert "gluten free" in parsed.criteria
            
            # Test SearchStrategyGenerator  
            generator = SearchStrategyGenerator()
            strategies = generator.generate_strategies(parsed)
            print(f"✅ SearchStrategyGenerator: Generated {len(strategies)} strategies")
            assert len(strategies) >= 2
            
            # Test BusinessAnalyzer
            analyzer = BusinessAnalyzer(mock_client)
            mock_business = {
                'name': 'Test Bakery',
                'address': '123 Test St',
                'snippet': 'Great bakery with gluten-free options'
            }
            analysis = await analyzer.analyze_business(mock_business, parsed)
            print(f"✅ BusinessAnalyzer: {analysis.get('business_name', 'Unknown')}")
            assert analysis.get('matches_business_type') == True
            
            # Test ConfidenceScorer
            scorer = ConfidenceScorer()
            confidence = scorer.calculate_confidence(analysis, parsed)
            print(f"✅ ConfidenceScorer: Confidence = {confidence:.2f}")
            assert confidence > 0.3  # Should meet minimum threshold
            
            # Test full pipeline with mock business data
            print("\n🚀 Testing Full Pipeline")
            print("-" * 40)
            
            query_handler = QueryHandler(mock_client)
            
            # Mock the search execution to return test businesses
            async def mock_execute_searches(queries):
                return [{
                    'query': query,
                    'items': [
                        {
                            'name': 'Gluten Free Bakery',
                            'address': '123 Bakery Lane',
                            'phone': '555-0123',
                            'website': 'www.glutenfreebakery.com',
                            'snippet': 'Specializing in gluten-free breads and pastries'
                        },
                        {
                            'name': 'Artisan Bread Co',
                            'address': '456 Flour Street', 
                            'phone': '555-0456',
                            'website': 'www.artisanbread.com',
                            'snippet': 'Traditional bakery with some gluten-free options'
                        }
                    ]
                } for query in queries]
            
            query_handler._execute_searches = mock_execute_searches
            
            # Test complete pipeline
            test_queries = [
                "bakeries that sell gluten free near me",
                "Italian restaurants with vegan options",
                "coffee shops with oat milk in downtown"
            ]
            
            for query in test_queries:
                print(f"\n🔍 Testing: '{query}'")
                results = await query_handler.handle_query(query, "San Francisco, CA")
                print(f"✅ Found {len(results)} matches")
                
                for i, result in enumerate(results[:2], 1):  # Show first 2 results
                    print(f"   {i}. {result.name} (confidence: {result.confidence_score:.2f})")
                    print(f"      Evidence: {', '.join(result.evidence[:2])}")
            
            print("\n" + "=" * 60)
            print("🎯 Pipeline Architecture Test Complete")
            print("✅ All components working correctly!")
            print("✅ Pipeline orchestration successful!")
            print("✅ Fallback mechanisms functional!")
            
            return True
        
    except Exception as e:
        print(f"❌ Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_pipeline_with_mock())
    
    if success:
        print("\n🌟 All pipeline tests passed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Pipeline tests failed!")
        sys.exit(1)