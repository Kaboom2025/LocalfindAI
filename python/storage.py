from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from datetime import datetime
import uuid
from dataclasses import dataclass
from pydantic import BaseModel

@dataclass
class Search:
    id: str
    query: str
    location: str
    results: str
    created_at: datetime

@dataclass
class Business:
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    rating: Optional[float] = None
    review_count: Optional[int] = None
    description: Optional[str] = None
    price_level: Optional[str] = None
    phone_number: Optional[str] = None
    website: Optional[str] = None
    opening_hours: Optional[str] = None
    distance: Optional[float] = None
    created_at: datetime = None
    match_status: Optional[str] = None
    confidence: Optional[int] = None
    match_reasoning: Optional[str] = None
    last_analyzed: Optional[datetime] = None

class InsertSearch(BaseModel):
    query: str
    location: str
    results: str

class InsertBusiness(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float
    rating: Optional[float] = None
    review_count: Optional[int] = None
    description: Optional[str] = None
    price_level: Optional[str] = None
    phone_number: Optional[str] = None
    website: Optional[str] = None
    opening_hours: Optional[str] = None
    distance: Optional[float] = None
    match_status: Optional[str] = None
    confidence: Optional[int] = None
    match_reasoning: Optional[str] = None
    last_analyzed: Optional[datetime] = None

class IStorage(ABC):
    @abstractmethod
    async def create_search(self, search: InsertSearch) -> Search:
        pass
    
    @abstractmethod
    async def get_search(self, id: str) -> Optional[Search]:
        pass
    
    @abstractmethod
    async def get_recent_searches(self, limit: int = 10) -> List[Search]:
        pass
    
    @abstractmethod
    async def create_business(self, business: InsertBusiness) -> Business:
        pass
    
    @abstractmethod
    async def get_business(self, id: str) -> Optional[Business]:
        pass
    
    @abstractmethod
    async def get_businesses_by_location(self, latitude: float, longitude: float, radius_miles: float) -> List[Business]:
        pass
    
    @abstractmethod
    async def create_multiple_businesses(self, businesses: List[InsertBusiness]) -> List[Business]:
        pass

class MemStorage(IStorage):
    def __init__(self):
        self.searches: Dict[str, Search] = {}
        self.businesses: Dict[str, Business] = {}
    
    async def create_search(self, insert_search: InsertSearch) -> Search:
        id = str(uuid.uuid4())
        search = Search(
            id=id,
            query=insert_search.query,
            location=insert_search.location,
            results=insert_search.results,
            created_at=datetime.now()
        )
        self.searches[id] = search
        return search
    
    async def get_search(self, id: str) -> Optional[Search]:
        return self.searches.get(id)
    
    async def get_recent_searches(self, limit: int = 10) -> List[Search]:
        searches = list(self.searches.values())
        searches.sort(key=lambda x: x.created_at, reverse=True)
        return searches[:limit]
    
    async def create_business(self, insert_business: InsertBusiness) -> Business:
        id = str(uuid.uuid4())
        business = Business(
            id=id,
            name=insert_business.name,
            address=insert_business.address,
            latitude=insert_business.latitude,
            longitude=insert_business.longitude,
            rating=insert_business.rating,
            review_count=insert_business.review_count,
            description=insert_business.description,
            price_level=insert_business.price_level,
            phone_number=insert_business.phone_number,
            website=insert_business.website,
            opening_hours=insert_business.opening_hours,
            distance=insert_business.distance,
            match_status=insert_business.match_status,
            confidence=insert_business.confidence,
            match_reasoning=insert_business.match_reasoning,
            last_analyzed=insert_business.last_analyzed,
            created_at=datetime.now()
        )
        self.businesses[id] = business
        return business
    
    async def get_business(self, id: str) -> Optional[Business]:
        return self.businesses.get(id)
    
    async def get_businesses_by_location(self, latitude: float, longitude: float, radius_miles: float) -> List[Business]:
        businesses = []
        for business in self.businesses.values():
            if business.distance is None or business.distance <= radius_miles:
                businesses.append(business)
        
        businesses.sort(key=lambda x: x.distance or 0)
        return businesses
    
    async def create_multiple_businesses(self, insert_businesses: List[InsertBusiness]) -> List[Business]:
        businesses = []
        for insert_business in insert_businesses:
            business = await self.create_business(insert_business)
            businesses.append(business)
        return businesses

storage = MemStorage()