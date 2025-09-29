import React from 'react';
import { Button } from '@/components/ui/button';
import type { QuickAction } from '@/types';
import { cn } from '@/lib/utils';
import {
  Navigation,
  Phone,
  Globe,
  Heart,
  Share2,
  Calendar,
  MapPin
} from 'lucide-react';

interface QuickActionButtonProps {
  action: QuickAction;
  variant?: 'default' | 'outline' | 'secondary' | 'ghost';
  size?: 'sm' | 'default' | 'lg';
  className?: string;
  onClick?: (action: QuickAction) => void;
}

const getActionIcon = (type: QuickAction['type']) => {
  switch (type) {
    case 'directions':
      return <Navigation className="h-4 w-4" />;
    case 'call':
      return <Phone className="h-4 w-4" />;
    case 'website':
      return <Globe className="h-4 w-4" />;
    case 'save':
      return <Heart className="h-4 w-4" />;
    case 'share':
      return <Share2 className="h-4 w-4" />;
    case 'book':
      return <Calendar className="h-4 w-4" />;
    default:
      return <MapPin className="h-4 w-4" />;
  }
};

const getActionVariant = (type: QuickAction['type']) => {
  switch (type) {
    case 'directions':
      return 'default';
    case 'call':
      return 'default';
    case 'save':
      return 'outline';
    case 'share':
      return 'outline';
    default:
      return 'outline';
  }
};

export const QuickActionButton: React.FC<QuickActionButtonProps> = ({
  action,
  variant,
  size = 'sm',
  className,
  onClick,
}) => {
  const handleClick = () => {
    if (onClick) {
      onClick(action);
    } else {
      // Default action handling
      handleDefaultAction(action);
    }
  };

  const handleDefaultAction = (action: QuickAction) => {
    switch (action.type) {
      case 'directions':
        // Open directions in default maps app
        if (action.data?.destination) {
          const { lat, lng } = action.data.destination;
          window.open(`https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}`, '_blank');
        }
        break;

      case 'call':
        if (action.data?.phone) {
          window.open(`tel:${action.data.phone}`);
        }
        break;

      case 'website':
        if (action.data?.url) {
          window.open(action.data.url, '_blank');
        }
        break;

      case 'share':
        if (navigator.share && action.data) {
          navigator.share({
            title: action.data.title,
            text: action.data.description,
            url: action.data.url || window.location.href,
          }).catch(console.error);
        } else {
          // Fallback to clipboard
          navigator.clipboard.writeText(action.data?.url || window.location.href);
        }
        break;

      case 'save':
        // Save to favorites (would integrate with user preferences)
        console.log('Save action:', action.data);
        break;

      case 'book':
        // Open booking interface
        if (action.data?.bookingUrl) {
          window.open(action.data.bookingUrl, '_blank');
        }
        break;

      default:
        console.log('Unknown action type:', action.type);
    }
  };

  return (
    <Button
      variant={variant || getActionVariant(action.type)}
      size={size}
      onClick={handleClick}
      className={cn("flex items-center gap-1", className)}
    >
      {getActionIcon(action.type)}
      <span>{action.label}</span>
    </Button>
  );
};

interface QuickActionsGroupProps {
  actions: QuickAction[];
  className?: string;
  onActionClick?: (action: QuickAction) => void;
}

export const QuickActionsGroup: React.FC<QuickActionsGroupProps> = ({
  actions,
  className,
  onActionClick,
}) => {
  if (actions.length === 0) return null;

  return (
    <div className={cn("flex flex-wrap gap-2", className)}>
      {actions.map((action) => (
        <QuickActionButton
          key={action.id}
          action={action}
          onClick={onActionClick}
        />
      ))}
    </div>
  );
};