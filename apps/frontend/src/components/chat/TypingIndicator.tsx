import React from 'react';
import { Card } from '@/components/ui/card';

export const TypingIndicator: React.FC = () => {
  return (
    <div className="flex w-full mb-4 justify-start animate-fade-in">
      <div className="max-w-[85%] sm:max-w-[70%]">
        <div className="flex items-end gap-2 mb-1">
          {/* AI Avatar */}
          <div className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold bg-secondary text-secondary-foreground">
            AI
          </div>

          {/* Typing bubble */}
          <div className="flex-1">
            <Card className="p-3 bg-card text-card-foreground mr-2 shadow-sm">
              <div className="typing-dots">
                <div
                  className="typing-dot"
                  style={{ '--delay': '0' } as React.CSSProperties}
                />
                <div
                  className="typing-dot"
                  style={{ '--delay': '1' } as React.CSSProperties}
                />
                <div
                  className="typing-dot"
                  style={{ '--delay': '2' } as React.CSSProperties}
                />
              </div>
            </Card>

            <div className="text-xs text-muted-foreground mt-1 px-1">
              AI is typing...
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};