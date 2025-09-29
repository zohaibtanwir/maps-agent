import { useEffect, useRef, useCallback } from 'react';
import { WebSocketService } from '@/services/websocket';
import { useChatStore } from '@/stores/chat-store';
import type { Message } from '@/types';

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/chat';

export const useWebSocket = () => {
  const wsRef = useRef<WebSocketService | null>(null);
  const {
    addMessage,
    setTyping,
    setConnectionStatus,
    setError,
  } = useChatStore();

  const connect = useCallback(async () => {
    if (wsRef.current?.isConnected) return;

    try {
      wsRef.current = new WebSocketService(WS_URL);

      // Set up message handlers
      wsRef.current.onMessage((message: Message) => {
        addMessage(message);
        useChatStore.setState({ isLoading: false });
      });

      wsRef.current.onTyping((status) => {
        setTyping(status.isTyping);
      });

      wsRef.current.onConnectionStatus((status) => {
        setConnectionStatus(status as any);
      });

      wsRef.current.onError((error) => {
        setError(error);
      });

      await wsRef.current.connect();
    } catch (error) {
      console.error('Failed to connect WebSocket:', error);
      setError('Failed to connect to chat service');
    }
  }, [addMessage, setTyping, setConnectionStatus, setError]);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.disconnect();
      wsRef.current = null;
    }
  }, []);

  const sendMessage = useCallback((content: string) => {
    if (wsRef.current?.isConnected) {
      wsRef.current.sendMessage(content);
    } else {
      setError('Not connected to chat service');
    }
  }, [setError]);

  const sendTypingStatus = useCallback((isTyping: boolean) => {
    if (wsRef.current?.isConnected) {
      wsRef.current.sendTypingStatus(isTyping);
    }
  }, []);

  // Connect on mount
  useEffect(() => {
    connect();

    // Cleanup on unmount
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  // Handle page visibility changes
  useEffect(() => {
    const handleVisibilityChange = () => {
      if (document.hidden) {
        // Page is hidden, optionally disconnect
      } else {
        // Page is visible, ensure connection
        if (!wsRef.current?.isConnected) {
          connect();
        }
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [connect]);

  return {
    connect,
    disconnect,
    sendMessage,
    sendTypingStatus,
    isConnected: wsRef.current?.isConnected ?? false,
    connectionState: wsRef.current?.connectionState ?? 'disconnected',
  };
};