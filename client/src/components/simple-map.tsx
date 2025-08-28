import { useEffect, useRef, useState } from 'react';
import { Business } from '@shared/schema';
import { BusinessCard } from './business-card';
import { Button } from '@/components/ui/button';
import { Locate, ZoomIn, ZoomOut } from 'lucide-react';

interface SimpleMapProps {
  businesses: Business[];
  selectedBusiness: Business | null;
  onBusinessSelect: (business: Business) => void;
  userLocation?: { latitude: number; longitude: number } | null;
  onLocationRequest?: () => void;
}

export function SimpleMap({
  businesses,
  selectedBusiness,
  onBusinessSelect,
  userLocation,
  onLocationRequest,
}: SimpleMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<any>(null);
  const markersRef = useRef<any[]>([]);
  const [mapReady, setMapReady] = useState(false);

  // Initialize map once when component mounts
  useEffect(() => {
    let mounted = true;

    const initMap = () => {
      if (!mounted || !mapRef.current) return;

      try {
        const center = userLocation
          ? { lat: userLocation.latitude, lng: userLocation.longitude }
          : { lat: 37.7749, lng: -122.4194 };

        mapInstance.current = new window.google.maps.Map(mapRef.current, {
          center,
          zoom: 13,
          styles: [
            {
              featureType: 'poi',
              elementType: 'labels',
              stylers: [{ visibility: 'off' }],
            },
          ],
        });

        if (mounted) {
          setMapReady(true);
        }
      } catch (error) {
        console.error('Map initialization failed:', error);
      }
    };

    // Load Google Maps if not available
    if (!window.google?.maps) {
      if (!document.querySelector('script[src*="maps.googleapis.com"]')) {
        const script = document.createElement('script');
        script.src = `https://maps.googleapis.com/maps/api/js?key=${import.meta.env.VITE_GOOGLE_MAPS_API_KEY}&libraries=places`;
        script.onload = initMap;
        script.onerror = () => console.error('Failed to load Google Maps');
        document.head.appendChild(script);
      }
    } else {
      initMap();
    }

    return () => {
      mounted = false;
    };
  }, []);

  // Update markers when businesses change
  useEffect(() => {
    if (!mapReady || !mapInstance.current) return;

    // Clear existing markers
    markersRef.current.forEach(marker => marker.setMap(null));
    markersRef.current = [];

    // Add new markers
    businesses.forEach((business) => {
      const marker = new window.google.maps.Marker({
        position: { lat: business.latitude, lng: business.longitude },
        map: mapInstance.current,
        title: business.name,
      });

      marker.addListener('click', () => {
        onBusinessSelect(business);
      });

      markersRef.current.push(marker);
    });

    // Fit bounds to show all markers
    if (businesses.length > 0) {
      const bounds = new window.google.maps.LatLngBounds();
      businesses.forEach(business => {
        bounds.extend({ lat: business.latitude, lng: business.longitude });
      });
      mapInstance.current.fitBounds(bounds);
    }
  }, [businesses, mapReady, onBusinessSelect]);

  // Center on selected business
  useEffect(() => {
    if (!mapReady || !mapInstance.current || !selectedBusiness) return;

    mapInstance.current.panTo({
      lat: selectedBusiness.latitude,
      lng: selectedBusiness.longitude
    });
    mapInstance.current.setZoom(15);
  }, [selectedBusiness, mapReady]);

  const handleCurrentLocation = () => {
    if (onLocationRequest) onLocationRequest();
    
    if (userLocation && mapInstance.current) {
      mapInstance.current.panTo({
        lat: userLocation.latitude,
        lng: userLocation.longitude
      });
      mapInstance.current.setZoom(15);
    }
  };

  return (
    <div className="flex-1 relative">
      <div ref={mapRef} className="w-full h-full bg-gray-200" data-testid="map-container">
        {!mapReady && (
          <div className="w-full h-full flex items-center justify-center text-gray-500">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-2 border-google-blue border-t-transparent mx-auto mb-4"></div>
              <p>Loading map...</p>
            </div>
          </div>
        )}
      </div>

      {/* Map Controls */}
      <div className="absolute top-4 right-4 space-y-2">
        <Button
          variant="secondary"
          size="sm"
          onClick={handleCurrentLocation}
          className="bg-white hover:bg-gray-50 shadow-lg p-3"
          data-testid="button-current-location"
        >
          <Locate className="w-4 h-4 text-google-blue" />
        </Button>
      </div>

      {/* Selected Business Card */}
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