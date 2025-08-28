import { Business } from '@shared/schema';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Star, MapPin, Clock, DollarSign, Phone, ExternalLink, X, CheckCircle, XCircle, HelpCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface BusinessCardProps {
  business: Business;
  onClose?: () => void;
  onClick?: (business: Business) => void;
  selected?: boolean;
  showCloseButton?: boolean;
  compact?: boolean;
}

export function BusinessCard({ 
  business, 
  onClose, 
  onClick, 
  selected = false, 
  showCloseButton = false,
  compact = false 
}: BusinessCardProps) {
  const handleClick = () => {
    if (onClick) {
      onClick(business);
    }
  };

  const renderStars = (rating?: number) => {
    if (!rating) return null;
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 >= 0.5;
    const stars = [];

    for (let i = 0; i < fullStars; i++) {
      stars.push(<Star key={i} className="w-4 h-4 fill-google-yellow text-google-yellow" />);
    }
    if (hasHalfStar) {
      stars.push(<Star key="half" className="w-4 h-4 fill-google-yellow text-google-yellow opacity-50" />);
    }
    for (let i = stars.length; i < 5; i++) {
      stars.push(<Star key={i} className="w-4 h-4 text-gray-300" />);
    }
    return stars;
  };

  const formatOpeningHours = () => {
    if (!business.openingHours) return "Hours unavailable";
    try {
      const hours = JSON.parse(business.openingHours);
      if (hours.open_now) {
        return "Open now";
      }
      return "Closed";
    } catch {
      return "Hours unavailable";
    }
  };

  const getMatchStatusDisplay = () => {
    if (!business.matchStatus) return null;
    
    switch (business.matchStatus) {
      case 'verified_match':
        return {
          icon: CheckCircle,
          color: 'text-green-600',
          bgColor: 'bg-green-50',
          borderColor: 'border-green-200',
          label: 'Verified Match',
          confidence: business.confidence || 0
        };
      case 'no_match':
        return {
          icon: XCircle,
          color: 'text-red-600',
          bgColor: 'bg-red-50',
          borderColor: 'border-red-200',
          label: 'Not a Match',
          confidence: business.confidence || 0
        };
      case 'limited_info':
      default:
        return {
          icon: HelpCircle,
          color: 'text-gray-500',
          bgColor: 'bg-gray-50',
          borderColor: 'border-gray-200',
          label: 'Limited Info',
          confidence: business.confidence || 0
        };
    }
  };

  const matchStatus = getMatchStatusDisplay();

  if (compact) {
    return (
      <div
        className={`p-4 border-b border-gray-100 hover:bg-gray-50 cursor-pointer transition-colors ${
          selected ? 'bg-blue-50 border-l-4 border-google-blue' : ''
        }`}
        onClick={handleClick}
        data-testid={`card-business-${business.id}`}
      >
        <div className="flex space-x-3">
          <div className="w-16 h-12 bg-gray-200 rounded-lg flex items-center justify-center">
            <MapPin className="w-6 h-6 text-gray-400" />
          </div>
          <div className="flex-1">
            <h3 className="font-medium text-google-grey" data-testid="text-business-name">{business.name}</h3>
            {business.rating && (
              <div className="flex items-center space-x-1 mt-1">
                <div className="flex">
                  {renderStars(business.rating)}
                </div>
                <span className="text-sm text-gray-600" data-testid="text-business-rating">
                  {business.rating} ({business.reviewCount || 0} reviews)
                </span>
              </div>
            )}
            <p className="text-sm text-gray-600 mt-1" data-testid="text-business-description">
              {business.description || "Local business"}
            </p>
            {/* Match Status Indicator */}
            {matchStatus && (
              <div className={`inline-flex items-center space-x-2 px-2 py-1 rounded-md text-xs mt-2 ${matchStatus.bgColor} ${matchStatus.borderColor} border`}>
                <matchStatus.icon className={`w-3 h-3 ${matchStatus.color}`} />
                <span className={matchStatus.color} data-testid="text-match-status">
                  {matchStatus.label}
                  {matchStatus.confidence > 0 && ` (${matchStatus.confidence}%)`}
                </span>
              </div>
            )}
            
            <div className="flex items-center space-x-4 mt-2 text-xs text-gray-500">
              <span className="flex items-center space-x-1">
                <MapPin className="w-3 h-3" />
                <span data-testid="text-business-distance">{business.distance?.toFixed(1) || 'N/A'} mi</span>
              </span>
              <span className="flex items-center space-x-1">
                <Clock className="w-3 h-3" />
                <span data-testid="text-business-hours">{formatOpeningHours()}</span>
              </span>
              {business.priceLevel && (
                <span className="flex items-center space-x-1">
                  <DollarSign className="w-3 h-3" />
                  <span data-testid="text-business-price">{business.priceLevel}</span>
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <Card className="bg-white shadow-xl">
      <CardContent className="p-4">
        <div className="flex items-start space-x-3">
          <div className="w-16 h-12 bg-gray-200 rounded-lg flex items-center justify-center">
            <MapPin className="w-6 h-6 text-gray-400" />
          </div>
          <div className="flex-1">
            <h3 className="font-medium text-google-grey" data-testid="text-business-name">{business.name}</h3>
            <p className="text-sm text-gray-600 mt-1" data-testid="text-business-address">{business.address}</p>
            
            {business.rating && (
              <div className="flex items-center space-x-1 mt-2">
                <div className="flex">
                  {renderStars(business.rating)}
                </div>
                <span className="text-sm text-gray-600" data-testid="text-business-rating">
                  {business.rating} ({business.reviewCount || 0} reviews)
                </span>
              </div>
            )}

            {/* Match Status Indicator for Full Card */}
            {matchStatus && (
              <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-md text-sm mt-3 ${matchStatus.bgColor} ${matchStatus.borderColor} border`}>
                <matchStatus.icon className={`w-4 h-4 ${matchStatus.color}`} />
                <span className={matchStatus.color} data-testid="text-match-status">
                  {matchStatus.label}
                  {matchStatus.confidence > 0 && ` (${matchStatus.confidence}% confidence)`}
                </span>
              </div>
            )}
            
            {/* Match Reasoning */}
            {business.matchReasoning && matchStatus && (
              <div className="mt-3 p-2 bg-gray-50 rounded-md">
                <p className="text-xs text-gray-600" data-testid="text-match-reasoning">
                  <span className="font-medium">Analysis:</span> {business.matchReasoning}
                </p>
              </div>
            )}

            <div className="flex items-center space-x-4 mt-3 text-xs text-gray-500">
              <span className="flex items-center space-x-1">
                <Clock className="w-3 h-3" />
                <span data-testid="text-business-hours">{formatOpeningHours()}</span>
              </span>
              {business.phoneNumber && (
                <span className="flex items-center space-x-1">
                  <Phone className="w-3 h-3" />
                  <span data-testid="text-business-phone">{business.phoneNumber}</span>
                </span>
              )}
              {business.website && (
                <a
                  href={business.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center space-x-1 text-google-blue hover:text-blue-600"
                  data-testid="link-business-website"
                >
                  <ExternalLink className="w-3 h-3" />
                  <span>Website</span>
                </a>
              )}
            </div>
          </div>
          {showCloseButton && onClose && (
            <Button
              variant="ghost"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                onClose();
              }}
              className="text-google-blue hover:text-blue-600 p-1"
              data-testid="button-close-business-card"
            >
              <X className="w-4 h-4" />
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
