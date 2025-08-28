#!/usr/bin/env python3
"""
Web Search Testing Script

This script tests the web search functionality in isolation, focusing on:
- Search query generation
- Web search execution
- Snippet extraction
- Results logging

Usage:
python test_web_search.py
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from typing import List, Dict, Any

# Add the python directory to the path to import services
sys.path.append(os.path.join(os.path.dirname(__file__), 'python'))

from services.openai_service import generate_search_query, perform_web_search

# Test cases for different business types and criteria
TEST_CASES = [
    {
        "business_name": "Sky Nursery",
        "location": "Bellevue, WA",
        "criteria": ["bonsai saplings"],
        "business_type": "nursery"
    },
    {
        "business_name": "Heartwoods Bonsai & Zen Arts",
        "location": "Seattle, WA", 
        "criteria": ["bonsai trees", "supplies"],
        "business_type": "bonsai specialty shop"
    },
    {
        "business_name": "West Seattle Nursery",
        "location": "Seattle, WA",
        "criteria": ["pre-bonsai", "juniper"],
        "business_type": "garden center"
    },
    {
        "business_name": "Urban Jungle Plant Shop",
        "location": "Seattle, WA",
        "criteria": ["indoor plants", "bonsai"],
        "business_type": "plant shop"
    },
    {
        "business_name": "Swansons Nursery",
        "location": "Seattle, WA",
        "criteria": ["bonsai", "gardening supplies"],
        "business_type": "nursery"
    }
]

async def test_search_query_generation(test_case: Dict) -> Dict[str, Any]:
    """Test search query generation for a single business"""
    print(f"🔍 Testing query generation for: {test_case['business_name']}")
    
    try:
        start_time = datetime.now()
        search_query = await generate_search_query(
            business_name=test_case['business_name'],
            location=test_case['location'],
            criteria=test_case['criteria'],
            business_type=test_case['business_type']
        )
        end_time = datetime.now()
        
        duration_ms = (end_time - start_time).total_seconds() * 1000
        
        result = {
            "business_name": test_case['business_name'],
            "input_criteria": test_case['criteria'],
            "generated_query": search_query,
            "query_length": len(search_query),
            "generation_time_ms": round(duration_ms, 2),
            "success": True,
            "timestamp": start_time.isoformat()
        }
        
        print(f"✅ Generated query: '{search_query}' ({len(search_query)} chars, {duration_ms:.1f}ms)")
        return result
        
    except Exception as e:
        error_result = {
            "business_name": test_case['business_name'],
            "input_criteria": test_case['criteria'],
            "generated_query": None,
            "query_length": 0,
            "generation_time_ms": 0,
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "timestamp": datetime.now().isoformat()
        }
        
        print(f"❌ Query generation failed: {e}")
        return error_result

async def test_web_search_execution(test_case: Dict) -> Dict[str, Any]:
    """Test complete web search execution for a single business"""
    print(f"🌐 Testing web search for: {test_case['business_name']}")
    
    try:
        start_time = datetime.now()
        search_result = await perform_web_search(
            business_name=test_case['business_name'],
            location=test_case['location'],
            criteria=test_case['criteria'],
            business_type=test_case['business_type']
        )
        end_time = datetime.now()
        
        duration_ms = (end_time - start_time).total_seconds() * 1000
        
        # Extract snippet details for analysis
        snippets_detail = []
        for i, snippet in enumerate(search_result.get('snippets', [])):
            snippets_detail.append({
                "index": i,
                "source": snippet.get('source', ''),
                "content_length": len(snippet.get('content', '')),
                "content_preview": snippet.get('content', '')[:100] + "..." if len(snippet.get('content', '')) > 100 else snippet.get('content', ''),
                "url": snippet.get('url', ''),
                "has_business_name": test_case['business_name'].lower() in snippet.get('content', '').lower()
            })
        
        result = {
            "business_name": test_case['business_name'],
            "input_criteria": test_case['criteria'],
            "search_query_used": search_result.get('search_query', ''),
            "total_snippets": len(search_result.get('snippets', [])),
            "content_available": search_result.get('content_available', False),
            "snippets_detail": snippets_detail,
            "search_time_ms": round(duration_ms, 2),
            "success": True,
            "timestamp": start_time.isoformat(),
            "error": search_result.get('error')
        }
        
        snippet_count = len(search_result.get('snippets', []))
        print(f"✅ Web search completed: {snippet_count} snippets extracted ({duration_ms:.1f}ms)")
        
        return result
        
    except Exception as e:
        error_result = {
            "business_name": test_case['business_name'],
            "input_criteria": test_case['criteria'],
            "search_query_used": None,
            "total_snippets": 0,
            "content_available": False,
            "snippets_detail": [],
            "search_time_ms": 0,
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "timestamp": datetime.now().isoformat()
        }
        
        print(f"❌ Web search failed: {e}")
        return error_result

async def run_comprehensive_test() -> Dict[str, Any]:
    """Run comprehensive web search tests and return results"""
    print("🚀 Starting Web Search Testing Suite")
    print(f"📋 Testing {len(TEST_CASES)} business cases")
    print("=" * 60)
    
    test_session = {
        "session_id": f"web_search_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "timestamp": datetime.now().isoformat(),
        "total_test_cases": len(TEST_CASES),
        "query_generation_results": [],
        "web_search_results": [],
        "summary": {}
    }
    
    # Test query generation for all cases
    print("\n🔍 PHASE 1: Testing Search Query Generation")
    print("-" * 40)
    
    for i, test_case in enumerate(TEST_CASES, 1):
        print(f"\n[{i}/{len(TEST_CASES)}] {test_case['business_name']}")
        query_result = await test_search_query_generation(test_case)
        test_session["query_generation_results"].append(query_result)
        
        # Add delay between requests to avoid rate limiting
        if i < len(TEST_CASES):
            await asyncio.sleep(1)
    
    # Test complete web search for all cases
    print("\n🌐 PHASE 2: Testing Complete Web Search")
    print("-" * 40)
    
    for i, test_case in enumerate(TEST_CASES, 1):
        print(f"\n[{i}/{len(TEST_CASES)}] {test_case['business_name']}")
        search_result = await test_web_search_execution(test_case)
        test_session["web_search_results"].append(search_result)
        
        # Add delay between requests to avoid rate limiting
        if i < len(TEST_CASES):
            await asyncio.sleep(2)
    
    # Generate summary statistics
    query_successes = sum(1 for r in test_session["query_generation_results"] if r["success"])
    search_successes = sum(1 for r in test_session["web_search_results"] if r["success"])
    total_snippets = sum(r["total_snippets"] for r in test_session["web_search_results"])
    avg_snippets = total_snippets / len(test_session["web_search_results"]) if test_session["web_search_results"] else 0
    
    test_session["summary"] = {
        "query_generation_success_rate": f"{query_successes}/{len(TEST_CASES)} ({query_successes/len(TEST_CASES)*100:.1f}%)",
        "web_search_success_rate": f"{search_successes}/{len(TEST_CASES)} ({search_successes/len(TEST_CASES)*100:.1f}%)",
        "total_snippets_extracted": total_snippets,
        "average_snippets_per_business": round(avg_snippets, 1),
        "businesses_with_snippets": sum(1 for r in test_session["web_search_results"] if r["total_snippets"] > 0),
        "zero_snippet_businesses": sum(1 for r in test_session["web_search_results"] if r["total_snippets"] == 0)
    }
    
    return test_session

def save_test_results(test_results: Dict[str, Any]):
    """Save test results to debug_logs directory"""
    # Ensure debug_logs directory exists
    debug_logs_dir = os.path.join(os.path.dirname(__file__), 'debug_logs')
    os.makedirs(debug_logs_dir, exist_ok=True)
    
    # Create filename with timestamp
    filename = f"web_search_test_{test_results['session_id'].split('_')[-2]}_{test_results['session_id'].split('_')[-1]}.json"
    filepath = os.path.join(debug_logs_dir, filename)
    
    # Save with pretty formatting
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(test_results, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Test results saved to: {filepath}")
    return filepath

def print_test_summary(test_results: Dict[str, Any]):
    """Print a summary of test results"""
    print("\n" + "=" * 60)
    print("📊 WEB SEARCH TEST SUMMARY")
    print("=" * 60)
    
    summary = test_results["summary"]
    print(f"Query Generation Success: {summary['query_generation_success_rate']}")
    print(f"Web Search Success:       {summary['web_search_success_rate']}")
    print(f"Total Snippets Extracted: {summary['total_snippets_extracted']}")
    print(f"Average Snippets/Business: {summary['average_snippets_per_business']}")
    print(f"Businesses with Snippets: {summary['businesses_with_snippets']}")
    print(f"Zero Snippet Businesses:  {summary['zero_snippet_businesses']}")
    
    # Show any failures
    failed_queries = [r for r in test_results["query_generation_results"] if not r["success"]]
    failed_searches = [r for r in test_results["web_search_results"] if not r["success"]]
    
    if failed_queries:
        print(f"\n❌ Query Generation Failures:")
        for failure in failed_queries:
            print(f"   - {failure['business_name']}: {failure['error']}")
    
    if failed_searches:
        print(f"\n❌ Web Search Failures:")
        for failure in failed_searches:
            print(f"   - {failure['business_name']}: {failure['error']}")
    
    # Show businesses with zero snippets
    zero_snippet_businesses = [r for r in test_results["web_search_results"] if r["total_snippets"] == 0 and r["success"]]
    if zero_snippet_businesses:
        print(f"\n⚠️  Businesses with Zero Snippets (but successful search):")
        for business in zero_snippet_businesses:
            print(f"   - {business['business_name']}: query='{business['search_query_used']}'")

async def main():
    """Main function to run the web search test"""
    try:
        # Run the comprehensive test
        test_results = await run_comprehensive_test()
        
        # Save results to JSON
        saved_file = save_test_results(test_results)
        
        # Print summary
        print_test_summary(test_results)
        
        print(f"\n🎉 Testing completed successfully!")
        print(f"📁 Detailed results saved to: {saved_file}")
        
    except Exception as e:
        print(f"\n💥 Test execution failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    # Run the async main function
    exit_code = asyncio.run(main())
    sys.exit(exit_code)