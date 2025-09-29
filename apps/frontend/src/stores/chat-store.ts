import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import type { Message, ChatState, ChatActions } from '@/types';

interface ChatStore extends ChatState, ChatActions {}

export const useChatStore = create<ChatStore>()(
  devtools(
    (set) => ({
      // State
      messages: [],
      isLoading: false,
      isTyping: false,
      connectionStatus: 'disconnected',
      error: undefined,

      // Actions
      sendMessage: (content: string) => {
        const userMessage: Message = {
          id: `user-${Date.now()}`,
          content,
          type: 'user',
          timestamp: new Date(),
        };

        set(
          (state) => ({
            messages: [...state.messages, userMessage],
            isLoading: true,
            error: undefined,
          }),
          false,
          'sendMessage'
        );
      },

      addMessage: (message: Message) => {
        set(
          (state) => ({
            messages: [...state.messages, message],
          }),
          false,
          'addMessage'
        );
      },

      updateMessage: (id: string, updates: Partial<Message>) => {
        set(
          (state) => ({
            messages: state.messages.map((msg) =>
              msg.id === id ? { ...msg, ...updates } : msg
            ),
          }),
          false,
          'updateMessage'
        );
      },

      clearMessages: () => {
        set(
          { messages: [] },
          false,
          'clearMessages'
        );
      },

      setTyping: (isTyping: boolean) => {
        set(
          { isTyping },
          false,
          'setTyping'
        );
      },

      setConnectionStatus: (connectionStatus: ChatState['connectionStatus']) => {
        set(
          { connectionStatus },
          false,
          'setConnectionStatus'
        );
      },

      setError: (error?: string) => {
        set(
          { error, isLoading: false },
          false,
          'setError'
        );
      },
    }),
    {
      name: 'chat-store',
    }
  )
);