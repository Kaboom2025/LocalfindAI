import { useState, useEffect } from 'react';
import { SearchBar } from '@/components/search-bar';
import { ResultsPanel } from '@/components/results-panel';
import { MapDisplay } from '@/components/map-display';
import { useSearch, useReverseGeocode } from '@/hooks/use-search';
import { useGeolocation } from '@/hooks/use-geolocation';
import { useToast } from '@/hooks/use-toast';
import { Business } from '@shared/schema';
import { MapPin } from 'lucide-react';

export default function Home() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [selectedBusiness, setSelectedBusiness] = useState<Business | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [userLocationAddress, setUserLocationAddress] = useState('');
  
  const { toast } = useToast();
  const geolocation = useGeolocation();
  const searchMutation = useSearch();
  const reverseGeocodeMutation = useReverseGeocode();

  // Get user address when location is available
  useEffect(() => {
    if (geolocation.latitude && geolocation.longitude && !userLocationAddress) {
      reverseGeocodeMutation.mutate(
        { latitude: geolocation.latitude, longitude: geolocation.longitude },
        {
          onSuccess: (data) => {
            setUserLocationAddress(data.address);
          },
          onError: () => {
            setUserLocationAddress(`${geolocation.latitude}, ${geolocation.longitude}`);
          }
        }
      );
    }
  }, [geolocation.latitude, geolocation.longitude, userLocationAddress]);

  // Handle geolocation errors
  useEffect(() => {
    if (geolocation.error) {
      toast({
        variant: "destructive",
        title: "Location Error",
        description: geolocation.error,
      });
    }
  }, [geolocation.error, toast]);

  const handleSearch = (query: string) => {
    setSearchQuery(query);
    
    const searchData = {
      query,
      latitude: geolocation.latitude || undefined,
      longitude: geolocation.longitude || undefined,
    };

    searchMutation.mutate(searchData, {
      onSuccess: (response) => {
        setBusinesses(response.businesses);
        setSelectedBusiness(null);
        
        if (response.businesses.length === 0) {
          toast({
            title: "No Results",
            description: "No businesses found for your search. Try a different query.",
          });
        } else {
          toast({
            title: "Search Complete",
            description: `Found ${response.businesses.length} businesses`,
          });
        }
      },
      onError: (error) => {
        console.error('Search error:', error);
        toast({
          variant: "destructive",
          title: "Search Failed",
          description: error instanceof Error ? error.message : "Unable to search businesses. Please try again.",
        });
      },
    });
  };

  const handleBusinessSelect = (business: Business) => {
    setSelectedBusiness(business);
  };

  const handleLocationRequest = () => {
    geolocation.getCurrentPosition();
  };

  return (
    <div className="min-h-screen bg-gray-50 text-google-grey">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200 relative z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <MapPin className="text-google-blue text-2xl w-6 h-6" />
                <h1 className="text-xl font-medium text-google-grey" data-testid="text-app-title">
                  LocalFind AI
                </h1>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Search Bar */}
      <SearchBar
        onSearch={handleSearch}
        loading={searchMutation.isPending}
        placeholder="Try: bakeries that sell gluten free near me"
      />

      {/* Main Content */}
      <main className="flex-1 relative">
        <div className="h-[calc(100vh-140px)] flex">
          <ResultsPanel
            businesses={businesses}
            selectedBusiness={selectedBusiness}
            onBusinessSelect={handleBusinessSelect}
            loading={searchMutation.isPending}
            query={searchQuery}
            location={userLocationAddress || (geolocation.hasLocation ? "Current location" : "")}
            totalResults={businesses.length}
          />
          
          <MapDisplay
            businesses={businesses}
            selectedBusiness={selectedBusiness}
            onBusinessSelect={handleBusinessSelect}
            userLocation={geolocation.hasLocation ? {
              latitude: geolocation.latitude!,
              longitude: geolocation.longitude!
            } : null}
            onLocationRequest={handleLocationRequest}
          />
        </div>
      </main>

      {/* Loading Overlay */}
      {searchMutation.isPending && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" data-testid="loading-overlay">
          <div className="bg-white rounded-lg p-6 flex items-center space-x-3">
            <div className="animate-spin rounded-full h-6 w-6 border-2 border-google-blue border-t-transparent"></div>
            <span className="text-google-grey font-medium" data-testid="text-loading">
              Finding businesses...
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
