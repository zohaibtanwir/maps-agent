import React, { useEffect, useRef } from 'react';
import type { MapData } from '@/types';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  MapPin,
  Navigation,
  ZoomIn,
  ZoomOut,
  Maximize2,
  RotateCcw
} from 'lucide-react';

interface MapDisplayProps {
  data: MapData;
  className?: string;
  height?: number;
}

export const MapDisplay: React.FC<MapDisplayProps> = ({
  data,
  className,
  height = 300,
}) => {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<any>(null);

  const { origin, destination, route, markers } = data;

  // Initialize map (placeholder for now - would integrate with Google Maps or similar)
  useEffect(() => {
    if (!mapRef.current) return;

    // This would be replaced with actual map initialization
    // For now, we'll show a placeholder with route information
    console.log('Map data:', data);

    return () => {
      // Cleanup map instance
      if (mapInstanceRef.current) {
        mapInstanceRef.current = null;
      }
    };
  }, [data]);

  const formatLocation = (location: { address?: string; name?: string }) => {
    return location.name || location.address || 'Unknown location';
  };

  return (
    <Card className={cn("overflow-hidden", className)}>
      <CardContent className="p-0">
        {/* Map container */}
        <div
          ref={mapRef}
          className="relative bg-muted/20 border-2 border-dashed border-muted"
          style={{ height: `${height}px` }}
        >
          {/* Placeholder content */}
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center text-muted-foreground">
              <MapPin className="h-8 w-8 mx-auto mb-2" />
              <div className="text-sm font-medium">Interactive Map</div>
              <div className="text-xs">
                Google Maps integration will be displayed here
              </div>
            </div>
          </div>

          {/* Map controls */}
          <div className="absolute top-2 right-2 flex flex-col gap-1">
            <Button
              variant="secondary"
              size="icon"
              className="h-8 w-8 bg-background/90 backdrop-blur-sm"
            >
              <ZoomIn className="h-4 w-4" />
            </Button>
            <Button
              variant="secondary"
              size="icon"
              className="h-8 w-8 bg-background/90 backdrop-blur-sm"
            >
              <ZoomOut className="h-4 w-4" />
            </Button>
            <Button
              variant="secondary"
              size="icon"
              className="h-8 w-8 bg-background/90 backdrop-blur-sm"
            >
              <RotateCcw className="h-4 w-4" />
            </Button>
            <Button
              variant="secondary"
              size="icon"
              className="h-8 w-8 bg-background/90 backdrop-blur-sm"
            >
              <Maximize2 className="h-4 w-4" />
            </Button>
          </div>

          {/* Route overlay info */}
          {route && (
            <div className="absolute bottom-2 left-2 right-2">
              <Card className="bg-background/90 backdrop-blur-sm">
                <CardContent className="p-3">
                  <div className="flex items-center justify-between">
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium">
                        {route.distance} • {route.duration}
                      </div>
                      {origin && destination && (
                        <div className="text-xs text-muted-foreground truncate">
                          {formatLocation(origin)} → {formatLocation(destination)}
                        </div>
                      )}
                    </div>
                    <Button size="sm" className="ml-2">
                      <Navigation className="h-3 w-3 mr-1" />
                      Start
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>

        {/* Route details */}
        {route && route.steps && route.steps.length > 0 && (
          <div className="p-4 border-t">
            <div className="text-sm font-medium mb-2">Turn-by-turn directions</div>
            <div className="space-y-2 max-h-32 overflow-y-auto">
              {route.steps.slice(0, 3).map((step, index) => (
                <div
                  key={index}
                  className="flex items-start gap-2 text-xs"
                >
                  <div className="w-4 h-4 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium mt-0.5">
                    {index + 1}
                  </div>
                  <div className="flex-1">
                    <div className="text-foreground">{step.instruction}</div>
                    <div className="text-muted-foreground">
                      {step.distance} • {step.duration}
                    </div>
                  </div>
                </div>
              ))}
              {route.steps.length > 3 && (
                <div className="text-xs text-muted-foreground text-center pt-1">
                  +{route.steps.length - 3} more steps
                </div>
              )}
            </div>
          </div>
        )}

        {/* Markers info */}
        {markers && markers.length > 0 && (
          <div className="p-4 border-t">
            <div className="text-sm font-medium mb-2">Locations</div>
            <div className="grid grid-cols-1 gap-2">
              {markers.slice(0, 3).map((marker) => (
                <div
                  key={marker.id}
                  className="flex items-center gap-2 text-xs"
                >
                  <div className={cn(
                    "w-3 h-3 rounded-full",
                    marker.type === 'origin' && "bg-green-500",
                    marker.type === 'destination' && "bg-red-500",
                    marker.type === 'business' && "bg-blue-500",
                    !marker.type && "bg-gray-500"
                  )} />
                  <div className="flex-1 truncate">
                    <div className="font-medium">
                      {marker.title || formatLocation(marker.position)}
                    </div>
                    {marker.description && (
                      <div className="text-muted-foreground">
                        {marker.description}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {markers.length > 3 && (
                <div className="text-xs text-muted-foreground text-center">
                  +{markers.length - 3} more locations
                </div>
              )}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};