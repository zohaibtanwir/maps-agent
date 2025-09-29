import React from 'react';
import type { TransportationData, TransportationRoute } from '@/types';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  Car,
  Train,
  Bike,
  PersonStanding,
  Zap,
  Clock,
  DollarSign,
  Leaf,
  ArrowRight
} from 'lucide-react';

interface TransportationTableProps {
  data: TransportationData;
  className?: string;
}

const getModeIcon = (mode: TransportationRoute['mode']) => {
  switch (mode) {
    case 'driving':
      return <Car className="h-4 w-4" />;
    case 'transit':
      return <Train className="h-4 w-4" />;
    case 'walking':
      return <PersonStanding className="h-4 w-4" />;
    case 'cycling':
      return <Bike className="h-4 w-4" />;
    case 'rideshare':
      return <Zap className="h-4 w-4" />;
    default:
      return <Car className="h-4 w-4" />;
  }
};

const getModeColor = (mode: TransportationRoute['mode']) => {
  switch (mode) {
    case 'driving':
      return 'text-blue-600 bg-blue-50 border-blue-200';
    case 'transit':
      return 'text-green-600 bg-green-50 border-green-200';
    case 'walking':
      return 'text-orange-600 bg-orange-50 border-orange-200';
    case 'cycling':
      return 'text-purple-600 bg-purple-50 border-purple-200';
    case 'rideshare':
      return 'text-pink-600 bg-pink-50 border-pink-200';
    default:
      return 'text-gray-600 bg-gray-50 border-gray-200';
  }
};

const formatMode = (mode: TransportationRoute['mode']) => {
  switch (mode) {
    case 'driving':
      return 'Driving';
    case 'transit':
      return 'Public Transit';
    case 'walking':
      return 'Walking';
    case 'cycling':
      return 'Cycling';
    case 'rideshare':
      return 'Rideshare';
    default:
      return 'Unknown';
  }
};

export const TransportationTable: React.FC<TransportationTableProps> = ({
  data,
  className,
}) => {
  const { routes, origin, destination } = data;

  // Sort routes by duration (shortest first)
  const sortedRoutes = [...routes].sort((a, b) => {
    const getDurationMinutes = (duration: string) => {
      const match = duration.match(/(\d+)/);
      return match ? parseInt(match[1]) : 0;
    };
    return getDurationMinutes(a.duration) - getDurationMinutes(b.duration);
  });

  const formatAddress = (address: string) => {
    return address.length > 30 ? address.substring(0, 30) + '...' : address;
  };

  return (
    <Card className={cn("w-full", className)}>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg">Transportation Options</CardTitle>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <span>{formatAddress(origin.address || 'Origin')}</span>
          <ArrowRight className="h-3 w-3" />
          <span>{formatAddress(destination.address || 'Destination')}</span>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        <div className="space-y-1">
          {sortedRoutes.map((route, index) => (
            <div
              key={index}
              className={cn(
                "flex items-center justify-between p-4 border-l-4 hover:bg-muted/50 transition-colors",
                getModeColor(route.mode),
                index === 0 && "bg-muted/30" // Highlight fastest option
              )}
            >
              {/* Left side - Mode and details */}
              <div className="flex items-center gap-3 flex-1">
                <div className={cn(
                  "p-2 rounded-lg border",
                  getModeColor(route.mode)
                )}>
                  {getModeIcon(route.mode)}
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm">
                      {formatMode(route.mode)}
                    </span>
                    {index === 0 && (
                      <span className="px-2 py-0.5 text-xs bg-green-100 text-green-700 rounded">
                        Fastest
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      <span>{route.duration}</span>
                    </div>

                    <div className="flex items-center gap-1">
                      <span>{route.distance}</span>
                    </div>

                    {route.cost && (
                      <div className="flex items-center gap-1">
                        <DollarSign className="h-3 w-3" />
                        <span>{route.cost}</span>
                      </div>
                    )}

                    {route.carbonFootprint && (
                      <div className="flex items-center gap-1">
                        <Leaf className="h-3 w-3" />
                        <span>{route.carbonFootprint}</span>
                      </div>
                    )}
                  </div>

                  {/* Departure/Arrival times */}
                  {(route.departureTime || route.arrivalTime) && (
                    <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
                      {route.departureTime && (
                        <span>Depart: {route.departureTime}</span>
                      )}
                      {route.arrivalTime && (
                        <span>Arrive: {route.arrivalTime}</span>
                      )}
                    </div>
                  )}
                </div>
              </div>

              {/* Right side - Action button */}
              <div className="ml-3">
                <Button
                  variant={index === 0 ? "default" : "outline"}
                  size="sm"
                  className="whitespace-nowrap"
                >
                  {route.mode === 'rideshare' ? 'Book Ride' : 'Get Directions'}
                </Button>
              </div>
            </div>
          ))}
        </div>

        {/* Summary footer */}
        <div className="p-4 border-t bg-muted/20">
          <div className="flex justify-between items-center text-sm">
            <span className="text-muted-foreground">
              {routes.length} option{routes.length !== 1 ? 's' : ''} available
            </span>
            <div className="flex items-center gap-4 text-xs text-muted-foreground">
              <span>⚡ = Fastest</span>
              <span>💰 = Cheapest</span>
              <span>🌱 = Eco-friendly</span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};