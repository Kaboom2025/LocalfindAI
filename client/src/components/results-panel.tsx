import { Business } from '@shared/schema';
import { BusinessCard } from './business-card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Button } from '@/components/ui/button';
import { MapPin, Map, CheckCircle, XCircle, HelpCircle, Search } from 'lucide-react';

interface ResultsPanelProps {
  businesses: Business[];
  selectedBusiness: Business | null;
  onBusinessSelect: (business: Business) => void;
  onLoadMore?: () => void;
  loading?: boolean;
  query?: string;
  location?: string;
  totalResults?: number;
  canLoadMore?: boolean;
}

export function ResultsPanel({
  businesses,
  selectedBusiness,
  onBusinessSelect,
  onLoadMore,
  loading = false,
  query = "",
  location = "",
  totalResults = 0,
  canLoadMore = false,
}: ResultsPanelProps) {
  if (businesses.length === 0 && !loading) {
    return (
      <div className="w-full md:w-96 bg-white border-r border-gray-200 flex flex-col overflow-hidden">
        <div className="p-4 border-b border-gray-100">
          <h2 className="text-lg font-medium text-google-grey" data-testid="text-no-results">
            No results found
          </h2>
        </div>
        <div className="flex-1 flex items-center justify-center p-8">
          <div className="text-center">
            <MapPin className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600" data-testid="text-no-results-message">
              Try a different search query or location
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full md:w-96 bg-white border-r border-gray-200 flex flex-col overflow-hidden">
      {/* Search Results Header */}
      <div className="p-4 border-b border-gray-100">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium text-google-grey" data-testid="text-results-count">
            {totalResults > 0 && (
              <span>
                {totalResults} result{totalResults !== 1 ? 's' : ''}
              </span>
            )}
            {query && (
              <span>
                {totalResults > 0 ? ' for' : 'Searching for'} "{query}"
              </span>
            )}
          </h2>
          <Button
            variant="ghost"
            size="sm"
            className="md:hidden p-2 hover:bg-gray-100"
            data-testid="button-toggle-map"
          >
            <Map className="w-4 h-4" />
          </Button>
        </div>
        {location && (
          <div className="flex items-center space-x-4 mt-2 text-sm text-gray-600">
            <span className="flex items-center space-x-1">
              <MapPin className="w-4 h-4 text-google-green" />
              <span data-testid="text-user-location">{location}</span>
            </span>
          </div>
        )}
        
        {/* Match Status Summary */}
        {!loading && businesses.length > 0 && (
          <div className="mt-3">
            <div className="flex items-center space-x-4 text-sm">
              {(() => {
                const verifiedCount = businesses.filter(b => b.matchStatus === 'verified_match').length;
                const limitedCount = businesses.filter(b => b.matchStatus === 'limited_info').length;
                const noMatchCount = businesses.filter(b => b.matchStatus === 'no_match').length;
                
                return (
                  <>
                    {verifiedCount > 0 && (
                      <span className="flex items-center space-x-1 text-green-600">
                        <CheckCircle className="w-4 h-4" />
                        <span>{verifiedCount} verified</span>
                      </span>
                    )}
                    {limitedCount > 0 && (
                      <span className="flex items-center space-x-1 text-gray-500">
                        <HelpCircle className="w-4 h-4" />
                        <span>{limitedCount} limited info</span>
                      </span>
                    )}
                    {noMatchCount > 0 && (
                      <span className="flex items-center space-x-1 text-red-600">
                        <XCircle className="w-4 h-4" />
                        <span>{noMatchCount} not matches</span>
                      </span>
                    )}
                  </>
                );
              })()}
            </div>
          </div>
        )}
      </div>

      {/* Results List */}
      <ScrollArea className="flex-1">
        {loading ? (
          <div className="p-4 space-y-4">
            {/* Enhanced loading state */}
            <div className="flex items-center space-x-3 p-4 bg-blue-50 rounded-lg border border-blue-200">
              <div className="animate-spin">
                <Search className="w-5 h-5 text-blue-600" />
              </div>
              <div className="flex-1">
                <p className="text-sm text-blue-800 font-medium">Finding businesses...</p>
                <p className="text-xs text-blue-600">Analyzing websites and criteria matching</p>
              </div>
            </div>
            
            {[1, 2, 3].map((i) => (
              <div key={i} className="animate-pulse">
                <div className="flex space-x-3">
                  <div className="w-16 h-12 bg-gray-200 rounded-lg"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                    <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                    <div className="h-3 bg-gray-200 rounded w-full"></div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <>
            {businesses.map((business) => (
              <BusinessCard
                key={business.id}
                business={business}
                selected={selectedBusiness?.id === business.id}
                onClick={onBusinessSelect}
                compact={true}
              />
            ))}

            {/* Load More Button */}
            {canLoadMore && onLoadMore && (
              <div className="p-4 text-center border-b border-gray-100">
                <Button
                  variant="ghost"
                  onClick={onLoadMore}
                  disabled={loading}
                  className="text-google-blue hover:text-blue-600 font-medium text-sm"
                  data-testid="button-load-more"
                >
                  Show more results
                </Button>
              </div>
            )}
          </>
        )}
      </ScrollArea>
    </div>
  );
}
