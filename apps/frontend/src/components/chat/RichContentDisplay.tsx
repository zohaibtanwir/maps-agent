import React from 'react';
import type { RichContent, MapData, BusinessData, TransportationData, QuickActionsData } from '@/types';
import { Card, CardContent } from '@/components/ui/card';
import { MapDisplay } from '@/components/content/MapDisplay';
import { BusinessCard } from '@/components/content/BusinessCard';
import { TransportationTable } from '@/components/content/TransportationTable';
import { QuickActionsGroup } from '@/components/content/QuickActionButton';

interface RichContentDisplayProps {
  content: RichContent;
}

export const RichContentDisplay: React.FC<RichContentDisplayProps> = ({
  content,
}) => {
  const renderContent = () => {
    switch (content.type) {
      case 'map':
        return (
          <MapDisplay
            data={content.data as MapData}
            height={250}
          />
        );

      case 'business_card':
        return (
          <BusinessCard
            business={content.data as BusinessData}
          />
        );

      case 'transportation_table':
        return (
          <TransportationTable
            data={content.data as TransportationData}
          />
        );

      case 'quick_actions':
        const quickActionsData = content.data as QuickActionsData;
        return (
          <div className="space-y-2">
            <div className="text-sm font-medium text-muted-foreground">
              Quick Actions
            </div>
            <QuickActionsGroup
              actions={quickActionsData.actions}
              onActionClick={(action) => {
                console.log('Quick action clicked:', action);
              }}
            />
          </div>
        );

      default:
        return (
          <Card className="border-2 border-dashed border-destructive">
            <CardContent className="p-4 text-center text-destructive">
              <div className="text-sm">Unknown Content Type</div>
              <div className="text-xs mt-1">
                Type: {content.type}
              </div>
            </CardContent>
          </Card>
        );
    }
  };

  return (
    <div className="w-full">
      {renderContent()}
    </div>
  );
};