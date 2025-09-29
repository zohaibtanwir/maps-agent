import React from 'react';
import type { BusinessData } from '@/types';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  Star,
  Phone,
  Globe,
  MapPin,
  Clock,
  Navigation,
  Heart,
  Share2
} from 'lucide-react';

interface BusinessCardProps {
  business: BusinessData;
  className?: string;
}

export const BusinessCard: React.FC<BusinessCardProps> = ({
  business,
  className,
}) => {
  const {
    name,
    address,
    phone,
    website,
    rating,
    totalRatings,
    priceLevel,
    categories,
    hours,
    photos,
  } = business;

  // Render star rating
  const renderRating = () => {
    if (!rating) return null;

    return (
      <div className="flex items-center gap-1">
        <div className="flex items-center">
          {[...Array(5)].map((_, i) => (
            <Star
              key={i}
              className={cn(
                "h-4 w-4",
                i < Math.floor(rating)
                  ? "text-yellow-400 fill-current"
                  : "text-gray-300"
              )}
            />
          ))}
        </div>
        <span className="text-sm font-medium">{rating.toFixed(1)}</span>
        {totalRatings && (
          <span className="text-sm text-muted-foreground">
            ({totalRatings.toLocaleString()})
          </span>
        )}
      </div>
    );
  };

  // Render price level
  const renderPriceLevel = () => {
    if (!priceLevel) return null;

    return (
      <div className="flex items-center">
        {[...Array(4)].map((_, i) => (
          <span
            key={i}
            className={cn(
              "text-sm",
              i < priceLevel ? "text-green-600" : "text-gray-300"
            )}
          >
            $
          </span>
        ))}
      </div>
    );
  };

  // Get current hours
  const getCurrentHours = () => {
    if (!hours || hours.length === 0) return null;

    const today = new Date().toLocaleDateString('en-US', { weekday: 'long' });
    const todayHours = hours.find(h => h.day.toLowerCase() === today.toLowerCase());

    return todayHours;
  };

  const currentHours = getCurrentHours();

  return (
    <Card className={cn("overflow-hidden", className)}>
      {/* Header with image/photo */}
      {photos && photos.length > 0 && (
        <div className="h-32 bg-muted relative overflow-hidden">
          <img
            src={photos[0]}
            alt={name}
            className="w-full h-full object-cover"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = 'none';
            }}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/20 to-transparent" />
        </div>
      )}

      <CardHeader className="pb-3">
        <div className="flex justify-between items-start gap-3">
          <div className="flex-1 min-w-0">
            <CardTitle className="text-lg leading-tight">{name}</CardTitle>
            <div className="flex flex-wrap items-center gap-2 mt-1">
              {categories.length > 0 && (
                <span className="text-sm text-muted-foreground">
                  {categories[0]}
                </span>
              )}
              {renderPriceLevel()}
            </div>
          </div>

          <div className="flex gap-1">
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <Heart className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <Share2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Rating */}
        {renderRating()}
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Address */}
        <div className="flex items-start gap-2">
          <MapPin className="h-4 w-4 text-muted-foreground mt-0.5 flex-shrink-0" />
          <span className="text-sm">{address}</span>
        </div>

        {/* Hours */}
        {currentHours && (
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-muted-foreground flex-shrink-0" />
            <div className="text-sm">
              <span className={cn(
                "font-medium",
                currentHours.isOpen ? "text-green-600" : "text-red-600"
              )}>
                {currentHours.isOpen ? "Open" : "Closed"}
              </span>
              <span className="text-muted-foreground ml-1">
                • {currentHours.hours}
              </span>
            </div>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex flex-wrap gap-2 pt-2">
          <Button variant="default" size="sm" className="flex-1">
            <Navigation className="h-4 w-4 mr-1" />
            Directions
          </Button>

          {phone && (
            <Button variant="outline" size="sm">
              <Phone className="h-4 w-4 mr-1" />
              Call
            </Button>
          )}

          {website && (
            <Button variant="outline" size="sm">
              <Globe className="h-4 w-4 mr-1" />
              Website
            </Button>
          )}
        </div>

        {/* Categories */}
        {categories.length > 1 && (
          <div className="flex flex-wrap gap-1 pt-2">
            {categories.slice(1, 4).map((category, index) => (
              <span
                key={index}
                className="px-2 py-1 text-xs bg-secondary text-secondary-foreground rounded-md"
              >
                {category}
              </span>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};