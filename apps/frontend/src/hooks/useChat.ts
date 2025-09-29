import { useCallback, useRef } from 'react';
import { useChatStore } from '@/stores/chat-store';
import { useWebSocket } from './useWebSocket';
import type { Message } from '@/types';

export const useChat = () => {
  const {
    messages,
    isLoading,
    isTyping,
    connectionStatus,
    error,
    sendMessage: sendMessageAction,
    clearMessages,
  } = useChatStore();

  const { sendMessage: sendWSMessage, sendTypingStatus } = useWebSocket();
  const typingTimeoutRef = useRef<number | null>(null);

  const sendMessage = useCallback((content: string) => {
    if (!content.trim()) return;

    // Add user message to store
    sendMessageAction(content);

    // Send message via WebSocket
    sendWSMessage(content);
  }, [sendMessageAction, sendWSMessage]);

  const handleTyping = useCallback((isTyping: boolean) => {
    // Clear existing timeout
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current);
    }

    if (isTyping) {
      // Send typing status
      sendTypingStatus(true);

      // Set timeout to stop typing indicator
      typingTimeoutRef.current = setTimeout(() => {
        sendTypingStatus(false);
      }, 3000);
    } else {
      // Stop typing immediately
      sendTypingStatus(false);
    }
  }, [sendTypingStatus]);

  const retryLastMessage = useCallback(() => {
    const lastUserMessage = messages
      .filter(msg => msg.type === 'user')
      .pop();

    if (lastUserMessage) {
      sendWSMessage(lastUserMessage.content);
    }
  }, [messages, sendWSMessage]);

  const getLastMessage = useCallback((): Message | undefined => {
    return messages[messages.length - 1];
  }, [messages]);

  const getMessageById = useCallback((id: string): Message | undefined => {
    return messages.find(msg => msg.id === id);
  }, [messages]);

  const hasMessages = messages.length > 0;
  const isConnected = connectionStatus === 'connected';
  const canSendMessage = isConnected && !isLoading;

  return {
    // State
    messages,
    isLoading,
    isTyping,
    connectionStatus,
    error,
    hasMessages,
    isConnected,
    canSendMessage,

    // Actions
    sendMessage,
    handleTyping,
    clearMessages,
    retryLastMessage,

    // Utilities
    getLastMessage,
    getMessageById,
  };
};