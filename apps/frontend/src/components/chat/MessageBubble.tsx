import React from 'react';
import type { Message } from '@/types';
import { cn } from '@/lib/utils';
import { Card } from '@/components/ui/card';
import { RichContentDisplay } from './RichContentDisplay';

interface MessageBubbleProps {
  message: Message;
  isLastMessage?: boolean;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  message,
}) => {
  const isUser = message.type === 'user';
  const timestamp = new Date(message.timestamp).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });

  return (
    <div
      className={cn(
        'flex w-full mb-4 animate-fade-in',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      <div
        className={cn(
          'max-w-[85%] sm:max-w-[70%]',
          isUser ? 'order-2' : 'order-1'
        )}
      >
        {/* Avatar/Icon */}
        <div
          className={cn(
            'flex items-end gap-2 mb-1',
            isUser ? 'flex-row-reverse' : 'flex-row'
          )}
        >
          <div
            className={cn(
              'w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold',
              isUser
                ? 'bg-primary text-primary-foreground'
                : 'bg-secondary text-secondary-foreground'
            )}
          >
            {isUser ? 'U' : 'AI'}
          </div>

          {/* Message content */}
          <div className="flex-1">
            <Card
              className={cn(
                'p-3 shadow-sm',
                isUser
                  ? 'bg-primary text-primary-foreground ml-2'
                  : 'bg-card text-card-foreground mr-2',
                message.isLoading && 'opacity-70'
              )}
            >
              {/* Text content */}
              <div className="text-sm leading-relaxed whitespace-pre-wrap">
                {message.content}
              </div>

              {/* Rich content */}
              {message.richContent && (
                <div className="mt-3">
                  <RichContentDisplay content={message.richContent} />
                </div>
              )}

              {/* Loading indicator */}
              {message.isLoading && (
                <div className="flex items-center gap-1 mt-2">
                  <div className="w-2 h-2 bg-current rounded-full animate-pulse" />
                  <div className="w-2 h-2 bg-current rounded-full animate-pulse" style={{ animationDelay: '0.2s' }} />
                  <div className="w-2 h-2 bg-current rounded-full animate-pulse" style={{ animationDelay: '0.4s' }} />
                </div>
              )}
            </Card>

            {/* Timestamp */}
            <div
              className={cn(
                'text-xs text-muted-foreground mt-1 px-1',
                isUser ? 'text-right' : 'text-left'
              )}
            >
              {timestamp}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};