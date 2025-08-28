import { useEffect, useRef, useState } from 'react';
import { Business } from '@shared/schema';
import { BusinessCard } from './business-card';
import { Button } from '@/components/ui/button';
import { Locate } from 'lucide-react';

interface MapDisplayProps {
  businesses: Business[];
  selectedBusiness: Business | null;
  onBusinessSelect: (business: Business) => void;
  userLocation?: { latitude: number; longitude: number } | null;
  onLocationRequest?: () => void;
}

export function MapDisplay({
  businesses,
  selectedBusiness,
  onBusinessSelect,
  userLocation,
  onLocationRequest,
}: MapDisplayProps) {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadMap = async () => {
      try {
        if (!mapContainerRef.current) return;

        // Simple fallback display when Google Maps is not available
        setIsLoading(false);
      } catch (err) {
        setError('Failed to load map');
        setIsLoading(false);
      }
    };

    loadMap();
  }, []);

  const handleCenterBusiness = (business: Business) => {
    onBusinessSelect(business);
  };

  if (error) {
    return (
      <div className="flex-1 bg-gray-100 flex items-center justify-center">
        <div className="text-center p-8">
          <h3 className="text-lg font-medium text-gray-900 mb-2">Map Unavailable</h3>
          <p className="text-gray-600 mb-4">Unable to load interactive map</p>
          {businesses.length > 0 && (
            <div className="text-sm text-gray-500">
              {businesses.length} business{businesses.length !== 1 ? 'es' : ''} found
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 relative bg-gray-50">
      <div ref={mapContainerRef} className="w-full h-full" data-testid="map-container">
        {isLoading ? (
          <div className="w-full h-full flex items-center justify-center">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-2 border-google-blue border-t-transparent mx-auto mb-4"></div>
              <p className="text-gray-600">Loading map...</p>
            </div>
          </div>
        ) : (
          <>
            {/* Business Grid View */}
            <div className="w-full h-full bg-gradient-to-br from-blue-50 to-green-50 p-6 overflow-auto">
              <div className="max-w-4xl mx-auto">
                <h2 className="text-xl font-medium text-gray-900 mb-6 text-center">
                  Business Locations
                </h2>
                
                {businesses.length === 0 ? (
                  <div className="text-center py-12">
                    <p className="text-gray-600">No businesses to display</p>
                    <p className="text-sm text-gray-500 mt-2">Search for businesses to see them here</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {businesses.map((business) => (
                      <div
                        key={business.id}
                        className={`p-4 bg-white rounded-lg shadow-sm border-2 transition-all cursor-pointer hover:shadow-md ${
                          selectedBusiness?.id === business.id
                            ? 'border-google-blue bg-blue-50'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                        onClick={() => handleCenterBusiness(business)}
                        data-testid={`map-business-${business.id}`}
                      >
                        <h3 className="font-medium text-gray-900 mb-2">{business.name}</h3>
                        <p className="text-sm text-gray-600 mb-2">{business.address}</p>
                        {business.rating && (
                          <div className="flex items-center mb-2">
                            <span className="text-yellow-500 mr-1">★</span>
                            <span className="text-sm text-gray-700">
                              {business.rating} ({business.reviewCount || 0} reviews)
                            </span>
                          </div>
                        )}
                        <div className="flex items-center justify-between">
                          <span className="text-xs text-gray-500">
                            {business.distance?.toFixed(1) || 'N/A'} mi away
                          </span>
                          {business.priceLevel && (
                            <span className="text-xs text-gray-600">
                              {business.priceLevel}
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>

      {/* Controls */}
      <div className="absolute top-4 right-4">
        <Button
          variant="secondary"
          size="sm"
          onClick={onLocationRequest}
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