import React, { useEffect, useRef, useCallback } from 'react';
import { useChat } from '@/hooks/useChat';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { MessageInput } from './MessageInput';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import {
  RefreshCw,
  Wifi,
  WifiOff,
  AlertCircle,
  MessageSquare,
  Trash2
} from 'lucide-react';

interface ChatContainerProps {
  className?: string;
}

export const ChatContainer: React.FC<ChatContainerProps> = ({
  className,
}) => {
  const {
    messages,
    isLoading,
    isTyping,
    connectionStatus,
    error,
    hasMessages,
    isConnected,
    canSendMessage,
    sendMessage,
    handleTyping,
    clearMessages,
    retryLastMessage,
  } = useChat();

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'end'
    });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping, scrollToBottom]);

  // Connection status indicator
  const renderConnectionStatus = () => {
    switch (connectionStatus) {
      case 'connected':
        return (
          <div className="flex items-center gap-2 text-green-600 text-sm">
            <Wifi className="h-4 w-4" />
            <span>Connected</span>
          </div>
        );
      case 'connecting':
        return (
          <div className="flex items-center gap-2 text-yellow-600 text-sm">
            <RefreshCw className="h-4 w-4 animate-spin" />
            <span>Connecting...</span>
          </div>
        );
      case 'disconnected':
        return (
          <div className="flex items-center gap-2 text-red-600 text-sm">
            <WifiOff className="h-4 w-4" />
            <span>Disconnected</span>
          </div>
        );
      case 'error':
        return (
          <div className="flex items-center gap-2 text-red-600 text-sm">
            <AlertCircle className="h-4 w-4" />
            <span>Connection Error</span>
          </div>
        );
      default:
        return null;
    }
  };

  // Empty state
  const renderEmptyState = () => (
    <div className="flex-1 flex items-center justify-center p-8">
      <Card className="max-w-md w-full">
        <CardHeader className="text-center">
          <div className="w-16 h-16 mx-auto mb-4 bg-primary/10 rounded-full flex items-center justify-center">
            <MessageSquare className="h-8 w-8 text-primary" />
          </div>
          <CardTitle>Welcome to Maps Chatbot</CardTitle>
        </CardHeader>
        <CardContent className="text-center space-y-3">
          <p className="text-muted-foreground">
            Ask me anything about directions, places, restaurants, or travel options.
            I'm here to help you navigate and discover!
          </p>
          <div className="space-y-2">
            <h4 className="font-semibold text-sm">Try asking:</h4>
            <ul className="text-sm text-muted-foreground space-y-1">
              <li>• "How do I get to Central Park?"</li>
              <li>• "Find Italian restaurants near me"</li>
              <li>• "Compare driving vs subway to airport"</li>
              <li>• "When should I leave to arrive by 3 PM?"</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );

  // Error state
  const renderError = () => error && (
    <div className="mx-4 mb-4">
      <Card className="border-destructive bg-destructive/5">
        <CardContent className="p-4">
          <div className="flex items-center gap-2 text-destructive">
            <AlertCircle className="h-4 w-4" />
            <span className="text-sm font-medium">Error</span>
          </div>
          <p className="text-sm text-destructive/80 mt-1">{error}</p>
          <Button
            variant="outline"
            size="sm"
            onClick={retryLastMessage}
            className="mt-2 text-destructive border-destructive hover:bg-destructive/10"
          >
            <RefreshCw className="h-3 w-3 mr-1" />
            Retry
          </Button>
        </CardContent>
      </Card>
    </div>
  );

  return (
    <div className={cn("flex flex-col h-full bg-background", className)}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b bg-card">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center">
            <MessageSquare className="h-4 w-4 text-primary-foreground" />
          </div>
          <div>
            <h1 className="font-semibold">Maps Assistant</h1>
            <p className="text-xs text-muted-foreground">
              Your AI travel companion
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {renderConnectionStatus()}

          {hasMessages && (
            <Button
              variant="ghost"
              size="sm"
              onClick={clearMessages}
              title="Clear conversation"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-hidden relative">
        <div
          ref={containerRef}
          className="h-full overflow-y-auto scroll-smooth"
        >
          {!hasMessages ? (
            renderEmptyState()
          ) : (
            <div className="p-4 space-y-1">
              {/* Error display */}
              {renderError()}

              {/* Messages */}
              {messages.map((message, index) => (
                <MessageBubble
                  key={message.id}
                  message={message}
                  isLastMessage={index === messages.length - 1}
                />
              ))}

              {/* Typing indicator */}
              {isTyping && <TypingIndicator />}

              {/* Scroll anchor */}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Loading overlay */}
        {isLoading && (
          <div className="absolute inset-0 bg-background/80 flex items-center justify-center">
            <div className="flex items-center gap-2 text-muted-foreground">
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span className="text-sm">Processing your request...</span>
            </div>
          </div>
        )}
      </div>

      {/* Message input */}
      <MessageInput
        onSendMessage={sendMessage}
        onTyping={handleTyping}
        disabled={!canSendMessage}
        placeholder={
          isConnected
            ? "Ask me anything about directions, places, or travel..."
            : "Connecting to chat service..."
        }
      />
    </div>
  );
};