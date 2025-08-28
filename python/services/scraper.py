import asyncio
import time
from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import re
from storage import Business

@dataclass
class ScrapingResult:
    business_id: str
    content: str
    success: bool
    error: Optional[str] = None
    scraped_at: datetime = None

    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.now()

@dataclass  
class BusinessAnalysisResult:
    business_id: str
    match_status: str  # 'verified_match' | 'no_match' | 'limited_info'
    confidence: int  # 0-100
    reasoning: str
    scraped_content: Optional[str] = None
    analysis_method: str = 'website_scraping'  # 'website_scraping' | 'google_search' | 'ai_inference'

class WebScraperService:
    def __init__(self):
        self.timeout = 15  # 15 seconds timeout
        self.max_retries = 2
    
    async def scrape_business_website(self, business: Business) -> ScrapingResult:
        start_time = time.time()
        
        try:
            if not business.website:
                return ScrapingResult(
                    business_id=business.id,
                    content='',
                    success=False,
                    error='No website available'
                )
            
            print(f"🕷️  Scraping {business.name}: {business.website}")
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            response = requests.get(
                business.website,
                headers=headers,
                timeout=self.timeout
            )
            
            if not response.ok:
                raise Exception(f"HTTP {response.status_code}: {response.reason}")
            
            html = response.text
            extracted_content = self._extract_relevant_content(html)
            
            duration = int((time.time() - start_time) * 1000)
            print(f"✅ Scraped {business.name} in {duration}ms ({len(extracted_content)} chars)")
            
            return ScrapingResult(
                business_id=business.id,
                content=extracted_content,
                success=True
            )
            
        except Exception as error:
            duration = int((time.time() - start_time) * 1000)
            error_message = str(error)
            
            print(f"❌ Failed to scrape {business.name} in {duration}ms: {error_message}")
            
            return ScrapingResult(
                business_id=business.id,
                content='',
                success=False,
                error=error_message
            )
    
    async def scrape_multiple_businesses(self, businesses: List[Business]) -> List[ScrapingResult]:
        print(f"🕷️  Starting parallel scraping of {len(businesses)} businesses...")
        
        # Create tasks for parallel execution
        tasks = [self.scrape_business_website(business) for business in businesses]
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        scraping_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                scraping_results.append(ScrapingResult(
                    business_id=businesses[i].id,
                    content='',
                    success=False,
                    error=str(result)
                ))
            else:
                scraping_results.append(result)
        
        success_count = sum(1 for r in scraping_results if r.success)
        print(f"🕷️  Scraping complete: {success_count}/{len(businesses)} successful")
        
        return scraping_results
    
    def _extract_relevant_content(self, html: str) -> str:
        try:
            # Parse HTML with BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style tags
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Priority content extraction - look for key sections
            priority_keywords = [
                'menu', 'products', 'services', 'inventory', 'catalog',
                'offerings', 'specialties', 'features', 'options',
                'gluten', 'vegan', 'dairy', 'lactose', 'organic',
                'hours', 'about', 'description'
            ]
            
            # Extract sentences that contain priority keywords
            sentences = re.split(r'[.!?]+', text)
            priority_sentences = []
            
            for sentence in sentences:
                if any(keyword.lower() in sentence.lower() for keyword in priority_keywords):
                    priority_sentences.append(sentence.strip())
            
            # If we found priority content, use that; otherwise use first part of full content
            if priority_sentences:
                content = '. '.join(priority_sentences)
            else:
                content = text
            
            # Limit content length to avoid token limits (approximately 2000 chars)
            if len(content) > 2000:
                content = content[:2000] + '...'
            
            return content
            
        except Exception as error:
            print(f'Content extraction error: {error}')
            return html[:500]  # Fallback to raw HTML snippet
    
    async def fallback_google_search(self, business_name: str, criteria: List[str]) -> str:
        try:
            search_query = f"{business_name} {' '.join(criteria)}"
            print(f"🔍 Fallback Google search: {search_query}")
            
            # Note: In a production environment, you would use Google Custom Search API
            # For now, return a placeholder indicating the search was attempted
            return f"Google search attempted for: {search_query}. This would contain search results in production."
            
        except Exception as error:
            print(f'Google search fallback error: {error}')
            return ''

scraper_service = WebScraperService()