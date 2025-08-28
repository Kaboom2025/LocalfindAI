import os
import math
import json
from typing import List, Optional, Dict, Any
import requests
from dotenv import load_dotenv
from storage import Business, InsertBusiness

# Load environment variables from .env file
load_dotenv()

class GooglePlacesResult:
    def __init__(self, data: Dict[str, Any]):
        self.place_id = data.get('place_id', '')
        self.name = data.get('name', '')
        self.formatted_address = data.get('formatted_address', '')
        self.geometry = data.get('geometry', {})
        self.rating = data.get('rating')
        self.user_ratings_total = data.get('user_ratings_total')
        self.price_level = data.get('price_level')
        self.opening_hours = data.get('opening_hours')
        self.formatted_phone_number = data.get('formatted_phone_number')
        self.website = data.get('website')
        self.types = data.get('types', [])

class GoogleMapsService:
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_MAPS_API_KEY')
        if not self.api_key:
            raise ValueError('Google Maps API key not found. Please set GOOGLE_MAPS_API_KEY in .env file')
    
    async def search_places(
        self,
        query: str,
        latitude: float,
        longitude: float,
        radius: int = 5000
    ) -> List[Business]:
        try:
            location = f"{latitude},{longitude}"
            url = f"https://maps.googleapis.com/maps/api/place/textsearch/json"
            params = {
                'query': query,
                'location': location,
                'radius': radius,
                'key': self.api_key
            }
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if data['status'] not in ['OK', 'ZERO_RESULTS']:
                error_msg = data.get('error_message', 'Unknown error')
                raise Exception(f"Google Places API error: {data['status']} - {error_msg}")
            
            businesses = []
            for place_data in data.get('results', []):
                place = GooglePlacesResult(place_data)
                business = self._transform_place_to_business({
                    'name': place.name,
                    'address': place.formatted_address,
                    'latitude': place.geometry.get('location', {}).get('lat', 0),
                    'longitude': place.geometry.get('location', {}).get('lng', 0),
                    'rating': place.rating,
                    'review_count': place.user_ratings_total,
                    'description': self._generate_description(place),
                    'price_level': self._format_price_level(place.price_level),
                    'phone_number': place.formatted_phone_number,
                    'website': place.website,
                    'opening_hours': json.dumps(place.opening_hours) if place.opening_hours else None,
                    'distance': self._calculate_distance(latitude, longitude, 
                                                       place.geometry.get('location', {}).get('lat', 0),
                                                       place.geometry.get('location', {}).get('lng', 0))
                })
                businesses.append(business)
            
            return businesses
            
        except Exception as error:
            print(f"Google Maps API error: {error}")
            raise Exception(f"Failed to search places: {str(error)}")
    
    def _transform_place_to_business(self, data: Dict[str, Any]) -> Business:
        return Business(
            id="",  # Will be set by storage
            name=data['name'],
            address=data['address'],
            latitude=data['latitude'],
            longitude=data['longitude'],
            rating=data['rating'],
            review_count=data['review_count'],
            description=data['description'],
            price_level=data['price_level'],
            phone_number=data['phone_number'],
            website=data['website'],
            opening_hours=data['opening_hours'],
            distance=data['distance']
        )
    
    def _generate_description(self, place: GooglePlacesResult) -> str:
        excluded_types = ["establishment", "point_of_interest", "premise"]
        types = [t for t in place.types if t not in excluded_types]
        if types:
            return ", ".join(types).replace("_", " ")
        return "Local business"
    
    def _format_price_level(self, price_level: Optional[int]) -> str:
        if not price_level:
            return "$"
        return "$" * min(price_level, 4)
    
    def _calculate_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        R = 3959  # Earth's radius in miles
        d_lat = self._to_radians(lat2 - lat1)
        d_lng = self._to_radians(lng2 - lng1)
        
        a = (math.sin(d_lat / 2) * math.sin(d_lat / 2) +
             math.cos(self._to_radians(lat1)) * math.cos(self._to_radians(lat2)) *
             math.sin(d_lng / 2) * math.sin(d_lng / 2))
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return round(R * c, 2)
    
    def _to_radians(self, degrees: float) -> float:
        return degrees * (math.pi / 180)
    
    async def reverse_geocode(self, latitude: float, longitude: float) -> str:
        try:
            url = "https://maps.googleapis.com/maps/api/geocode/json"
            params = {
                'latlng': f"{latitude},{longitude}",
                'key': self.api_key
            }
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if data['status'] == 'OK' and data['results']:
                return data['results'][0]['formatted_address']
            
            return f"{latitude}, {longitude}"
            
        except Exception as error:
            print(f"Reverse geocoding error: {error}")
            return f"{latitude}, {longitude}"

maps_service = GoogleMapsService()