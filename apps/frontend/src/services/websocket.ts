import type { WebSocketMessage, Message, TypingStatus } from '@/types';

export class WebSocketService {
  private ws: WebSocket | null = null;
  private url: string;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private isReconnecting = false;
  private messageHandlers: Map<string, (data: any) => void> = new Map();

  constructor(url: string) {
    this.url = url;
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.reconnectAttempts = 0;
          this.isReconnecting = false;
          this.notifyConnectionStatus('connected');
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            this.handleMessage(message);
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error);
          }
        };

        this.ws.onclose = (event) => {
          console.log('WebSocket disconnected:', event.code, event.reason);
          this.notifyConnectionStatus('disconnected');

          if (!event.wasClean && !this.isReconnecting) {
            this.scheduleReconnect();
          }
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          this.notifyConnectionStatus('error');
          reject(error);
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
    }
  }

  sendMessage(content: string): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      const message: WebSocketMessage = {
        type: 'message',
        data: { content, timestamp: new Date().toISOString() }
      };
      this.ws.send(JSON.stringify(message));
    } else {
      console.error('WebSocket is not connected');
      this.notifyConnectionStatus('error');
    }
  }

  sendTypingStatus(isTyping: boolean): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      const message: WebSocketMessage = {
        type: 'typing',
        data: { isTyping }
      };
      this.ws.send(JSON.stringify(message));
    }
  }

  onMessage(handler: (message: Message) => void): void {
    this.messageHandlers.set('message', handler);
  }

  onTyping(handler: (status: TypingStatus) => void): void {
    this.messageHandlers.set('typing', handler);
  }

  onConnectionStatus(handler: (status: string) => void): void {
    this.messageHandlers.set('connection', handler);
  }

  onError(handler: (error: string) => void): void {
    this.messageHandlers.set('error', handler);
  }

  private handleMessage(wsMessage: WebSocketMessage): void {
    const handler = this.messageHandlers.get(wsMessage.type);
    if (handler) {
      handler(wsMessage.data);
    }
  }

  private notifyConnectionStatus(status: string): void {
    const handler = this.messageHandlers.get('connection');
    if (handler) {
      handler(status);
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('Max reconnection attempts reached');
      this.notifyConnectionStatus('error');
      return;
    }

    this.isReconnecting = true;
    this.notifyConnectionStatus('connecting');

    setTimeout(() => {
      this.reconnectAttempts++;
      console.log(`Attempting to reconnect... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);

      this.connect().catch(() => {
        this.scheduleReconnect();
      });
    }, this.reconnectDelay * Math.pow(2, this.reconnectAttempts)); // Exponential backoff
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  get connectionState(): string {
    if (!this.ws) return 'disconnected';

    switch (this.ws.readyState) {
      case WebSocket.CONNECTING:
        return 'connecting';
      case WebSocket.OPEN:
        return 'connected';
      case WebSocket.CLOSING:
        return 'disconnecting';
      case WebSocket.CLOSED:
        return 'disconnected';
      default:
        return 'unknown';
    }
  }
}