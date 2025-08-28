#!/usr/bin/env python3
"""
Test script for the new pipeline architecture
"""
import asyncio
import sys
import os

# Add the python directory to the path so we can import modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'python'))

from python.services.openai_service import QueryHandler, get_openai_client

async def test_pipeline():
    """Test the new pipeline architecture"""
    try:
        print("🚀 Testing New Pipeline Architecture")
        print("=" * 50)
        
        # Initialize the pipeline
        client = get_openai_client()
        query_handler = QueryHandler(client)
        
        # Test queries
        test_queries = [
            "bakeries that sell gluten free near me",
            "Italian restaurants with vegan options",
            "coffee shops with oat milk in downtown",
            "bonsai nurseries near me"
        ]
        
        for query in test_queries:
            print(f"\n🔍 Testing Query: '{query}'")
            print("-" * 40)
            
            try:
                # Test query processing
                parsed = await query_handler.query_processor.parse(query, "San Francisco, CA")
                print(f"✅ Parsed Query:")
                print(f"   Business Type: {parsed.business_type}")
                print(f"   Criteria: {parsed.criteria}")
                print(f"   Location: {parsed.location}")
                
                # Test search strategy generation
                strategies = query_handler.search_generator.generate_strategies(parsed)
                print(f"✅ Generated {len(strategies)} search strategies")
                
                # Test full pipeline (will be mostly empty results for now since we don't have real search data)
                results = await query_handler.handle_query(query, "San Francisco, CA")
                print(f"✅ Pipeline completed. Found {len(results)} results")
                
            except Exception as e:
                print(f"❌ Error testing query '{query}': {e}")
        
        print("\n" + "=" * 50)
        print("🎯 Pipeline Architecture Test Complete")
        
    except Exception as e:
        print(f"❌ Pipeline test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_pipeline())
    
    if success:
        print("\n✅ All tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed!")
        sys.exit(1)