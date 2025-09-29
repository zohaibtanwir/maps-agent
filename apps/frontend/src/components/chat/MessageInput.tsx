import React, { useState, useRef, useCallback, type KeyboardEvent } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Send, Mic } from 'lucide-react';
import { cn } from '@/lib/utils';

interface MessageInputProps {
  onSendMessage: (message: string) => void;
  onTyping?: (isTyping: boolean) => void;
  disabled?: boolean;
  placeholder?: string;
  className?: string;
}

export const MessageInput: React.FC<MessageInputProps> = ({
  onSendMessage,
  onTyping,
  disabled = false,
  placeholder = "Ask me anything about directions, places, or travel...",
  className,
}) => {
  const [message, setMessage] = useState('');
  const [isComposing, setIsComposing] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const typingTimeoutRef = useRef<number | null>(null);

  const handleSend = useCallback(() => {
    const trimmedMessage = message.trim();
    if (!trimmedMessage || disabled) return;

    onSendMessage(trimmedMessage);
    setMessage('');

    // Stop typing indicator
    if (onTyping) {
      onTyping(false);
    }

    // Clear typing timeout
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current);
      typingTimeoutRef.current = null;
    }

    // Focus back on input
    setTimeout(() => {
      inputRef.current?.focus();
    }, 100);
  }, [message, disabled, onSendMessage, onTyping]);

  const handleKeyDown = useCallback((e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !isComposing) {
      e.preventDefault();
      handleSend();
    }
  }, [handleSend, isComposing]);

  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setMessage(value);

    // Handle typing indicator
    if (onTyping) {
      // Clear existing timeout
      if (typingTimeoutRef.current) {
        clearTimeout(typingTimeoutRef.current);
      }

      // Send typing status if there's content
      if (value.trim()) {
        onTyping(true);

        // Set timeout to stop typing after 3 seconds of inactivity
        typingTimeoutRef.current = setTimeout(() => {
          onTyping(false);
        }, 3000);
      } else {
        onTyping(false);
      }
    }
  }, [onTyping]);

  const handleCompositionStart = useCallback(() => {
    setIsComposing(true);
  }, []);

  const handleCompositionEnd = useCallback(() => {
    setIsComposing(false);
  }, []);

  // Quick action suggestions
  const quickActions = [
    "Directions to the nearest coffee shop",
    "Best Italian restaurants nearby",
    "How to get to Times Square",
    "Compare transportation options to airport",
  ];

  const canSend = message.trim().length > 0 && !disabled;

  return (
    <div className={cn("border-t bg-background p-4", className)}>
      {/* Quick action suggestions */}
      {message.length === 0 && (
        <div className="mb-3">
          <div className="text-xs text-muted-foreground mb-2">Quick suggestions:</div>
          <div className="flex flex-wrap gap-2">
            {quickActions.map((action, index) => (
              <Button
                key={index}
                variant="outline"
                size="sm"
                onClick={() => setMessage(action)}
                disabled={disabled}
                className="text-xs h-7"
              >
                {action}
              </Button>
            ))}
          </div>
        </div>
      )}

      {/* Input area */}
      <div className="flex items-end gap-2">
        <div className="flex-1 relative">
          <Input
            ref={inputRef}
            value={message}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            onCompositionStart={handleCompositionStart}
            onCompositionEnd={handleCompositionEnd}
            placeholder={placeholder}
            disabled={disabled}
            className="min-h-[44px] px-4 py-3 pr-12 resize-none"
            maxLength={1000}
          />

          {/* Character count */}
          <div className="absolute bottom-1 right-2 text-xs text-muted-foreground">
            {message.length}/1000
          </div>
        </div>

        {/* Voice input button (future feature) */}
        <Button
          variant="outline"
          size="icon"
          disabled={true} // Disabled for now
          className="min-w-[44px] h-[44px]"
          title="Voice input (coming soon)"
        >
          <Mic className="h-4 w-4" />
        </Button>

        {/* Send button */}
        <Button
          onClick={handleSend}
          disabled={!canSend}
          className="min-w-[44px] h-[44px]"
          size="icon"
        >
          <Send className="h-4 w-4" />
        </Button>
      </div>

      {/* Connection status indicator */}
      {disabled && (
        <div className="text-xs text-muted-foreground text-center mt-2">
          Connecting to chat service...
        </div>
      )}
    </div>
  );
};