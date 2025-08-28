import { useEffect, useRef, useState } from 'react';
import { Business } from '@shared/schema';
import { BusinessCard } from './business-card';
import { Button } from '@/components/ui/button';
import { Locate, ZoomIn, ZoomOut } from 'lucide-react';

declare global {
  interface Window {
    google: any;
    initMap: () => void;
  }
}

interface MapPanelProps {
  businesses: Business[];
  selectedBusiness: Business | null;
  onBusinessSelect: (business: Business) => void;
  userLocation?: { latitude: number; longitude: number } | null;
  onLocationRequest?: () => void;
}

export function MapPanel({
  businesses,
  selectedBusiness,
  onBusinessSelect,
  userLocation,
  onLocationRequest,
}: MapPanelProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<any>(null);
  const markersRef = useRef<any[]>([]);
  const infoWindowRef = useRef<any>(null);
  const [mapLoaded, setMapLoaded] = useState(false);

  // Cleanup function to remove global callback
  useEffect(() => {
    return () => {
      if (window.initMap) {
        delete window.initMap;
      }
    };
  }, []);

  // Initialize Google Maps
  useEffect(() => {
    const initializeMap = () => {
      if (!mapRef.current || !window.google?.maps?.Map) return;

      const defaultCenter = userLocation
        ? { lat: userLocation.latitude, lng: userLocation.longitude }
        : { lat: 37.7749, lng: -122.4194 }; // Default to San Francisco

      try {
        mapInstance.current = new window.google.maps.Map(mapRef.current, {
          center: defaultCenter,
          zoom: 13,
          styles: [
            {
              featureType: 'poi',
              elementType: 'labels',
              stylers: [{ visibility: 'off' }],
            },
          ],
        });

        infoWindowRef.current = new window.google.maps.InfoWindow();
        setMapLoaded(true);
      } catch (error) {
        console.error('Failed to initialize Google Maps:', error);
      }
    };

    // Check if script already exists
    const existingScript = document.querySelector('script[src*="maps.googleapis.com"]');
    
    if (!window.google?.maps && !existingScript) {
      const script = document.createElement('script');
      script.src = `https://maps.googleapis.com/maps/api/js?key=${import.meta.env.VITE_GOOGLE_MAPS_API_KEY}&libraries=places&loading=async&callback=initMap`;
      script.async = true;
      script.defer = true;
      
      // Set up global callback
      window.initMap = initializeMap;
      
      script.onerror = () => {
        console.error('Failed to load Google Maps API');
      };
      
      document.head.appendChild(script);
    } else if (window.google?.maps) {
      initializeMap();
    }
  }, [userLocation]);

  // Update markers when businesses change
  useEffect(() => {
    if (!mapLoaded || !mapInstance.current) return;

    // Clear existing markers
    markersRef.current.forEach((marker) => marker.setMap(null));
    markersRef.current = [];

    // Create markers for businesses
    businesses.forEach((business) => {
      const marker = new window.google.maps.Marker({
        position: { lat: business.latitude, lng: business.longitude },
        map: mapInstance.current,
        title: business.name,
        icon: {
          url: 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(`
            <svg width="32" height="32" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
              <circle cx="16" cy="16" r="12" fill="#FBBC04" stroke="#fff" stroke-width="2"/>
              <circle cx="16" cy="16" r="6" fill="#fff"/>
            </svg>
          `),
          scaledSize: new window.google.maps.Size(32, 32),
          anchor: new window.google.maps.Point(16, 16),
        },
      });

      marker.addListener('click', () => {
        onBusinessSelect(business);
        
        // Show info window
        const content = `
          <div style="max-width: 200px;">
            <h3 style="margin: 0 0 8px 0; font-weight: 500;">${business.name}</h3>
            <p style="margin: 0 0 4px 0; font-size: 12px; color: #666;">${business.address}</p>
            ${business.rating ? `<p style="margin: 0; font-size: 12px; color: #666;">★ ${business.rating} (${business.reviewCount || 0} reviews)</p>` : ''}
          </div>
        `;
        
        infoWindowRef.current.setContent(content);
        infoWindowRef.current.open(mapInstance.current, marker);
      });

      markersRef.current.push(marker);
    });

    // Fit map to show all markers
    if (businesses.length > 0) {
      const bounds = new window.google.maps.LatLngBounds();
      businesses.forEach((business) => {
        bounds.extend({ lat: business.latitude, lng: business.longitude });
      });
      mapInstance.current.fitBounds(bounds);
    }
  }, [businesses, mapLoaded, onBusinessSelect]);

  // Center map on selected business
  useEffect(() => {
    if (!mapLoaded || !mapInstance.current || !selectedBusiness) return;

    const center = { lat: selectedBusiness.latitude, lng: selectedBusiness.longitude };
    mapInstance.current.panTo(center);
    mapInstance.current.setZoom(15);

    // Highlight selected marker
    markersRef.current.forEach((marker, index) => {
      const business = businesses[index];
      const isSelected = business?.id === selectedBusiness.id;
      
      marker.setIcon({
        url: 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(`
          <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
            <circle cx="20" cy="20" r="16" fill="${isSelected ? '#4285F4' : '#FBBC04'}" stroke="#fff" stroke-width="2"/>
            <circle cx="20" cy="20" r="8" fill="#fff"/>
          </svg>
        `),
        scaledSize: new window.google.maps.Size(isSelected ? 40 : 32, isSelected ? 40 : 32),
        anchor: new window.google.maps.Point(isSelected ? 20 : 16, isSelected ? 20 : 16),
      });
    });
  }, [selectedBusiness, businesses, mapLoaded]);

  const handleCurrentLocation = () => {
    if (onLocationRequest) {
      onLocationRequest();
    }
    
    if (userLocation && mapInstance.current) {
      const center = { lat: userLocation.latitude, lng: userLocation.longitude };
      mapInstance.current.panTo(center);
      mapInstance.current.setZoom(15);
    }
  };

  const handleZoomIn = () => {
    if (mapInstance.current) {
      mapInstance.current.setZoom(mapInstance.current.getZoom() + 1);
    }
  };

  const handleZoomOut = () => {
    if (mapInstance.current) {
      mapInstance.current.setZoom(mapInstance.current.getZoom() - 1);
    }
  };

  return (
    <div className="flex-1 relative">
      {/* Map Container */}
      <div ref={mapRef} className="w-full h-full relative" data-testid="map-container">
        {!mapLoaded && (
          <div className="w-full h-full bg-gray-200 flex items-center justify-center text-gray-500">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-2 border-google-blue border-t-transparent mx-auto mb-4"></div>
              <p data-testid="text-loading-map">Loading map...</p>
            </div>
          </div>
        )}
      </div>

      {/* Map Controls Overlay */}
      <div className="absolute top-4 right-4 space-y-2">
        <Button
          variant="secondary"
          size="sm"
          onClick={handleCurrentLocation}
          className="bg-white hover:bg-gray-50 shadow-lg rounded-lg p-3 transition-colors"
          data-testid="button-current-location"
        >
          <Locate className="w-4 h-4 text-google-blue" />
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={handleZoomIn}
          className="bg-white hover:bg-gray-50 shadow-lg rounded-lg p-3 transition-colors"
          data-testid="button-zoom-in"
        >
          <ZoomIn className="w-4 h-4 text-google-grey" />
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={handleZoomOut}
          className="bg-white hover:bg-gray-50 shadow-lg rounded-lg p-3 transition-colors"
          data-testid="button-zoom-out"
        >
          <ZoomOut className="w-4 h-4 text-google-grey" />
        </Button>
      </div>

      {/* Selected Business Info Card */}
      {selectedBusiness && (
        <div className="absolute bottom-4 left-4 right-4" data-testid="selected-business-card">
          <BusinessCard
            business={selectedBusiness}
            onClose={() => onBusinessSelect(null as any)}
            showCloseButton={true}
            compact={false}
          />
        </div>
      )}
    </div>
  );
}
