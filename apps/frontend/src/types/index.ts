// Chat Message Types
export interface Message {
  id: string;
  content: string;
  type: 'user' | 'assistant';
  timestamp: Date;
  richContent?: RichContent;
  isLoading?: boolean;
}

export interface RichContent {
  type: 'map' | 'business_card' | 'transportation_table' | 'quick_actions';
  data: MapData | BusinessData | TransportationData | QuickActionsData;
}

// Map Types
export interface MapData {
  origin?: Location;
  destination?: Location;
  route?: RouteData;
  markers?: Marker[];
  bounds?: LatLngBounds;
}

export interface Location {
  lat: number;
  lng: number;
  address?: string;
  name?: string;
}

export interface RouteData {
  points: Location[];
  distance: string;
  duration: string;
  steps: RouteStep[];
}

export interface RouteStep {
  instruction: string;
  distance: string;
  duration: string;
  polyline?: string;
}

export interface Marker {
  id: string;
  position: Location;
  title?: string;
  description?: string;
  type?: 'origin' | 'destination' | 'waypoint' | 'business';
}

export interface LatLngBounds {
  north: number;
  south: number;
  east: number;
  west: number;
}

// Business Types
export interface BusinessData {
  id: string;
  name: string;
  address: string;
  phone?: string;
  website?: string;
  rating?: number;
  totalRatings?: number;
  priceLevel?: number;
  categories: string[];
  hours?: OpeningHours[];
  photos?: string[];
  location: Location;
}

export interface OpeningHours {
  day: string;
  hours: string;
  isOpen?: boolean;
}

// Transportation Types
export interface TransportationData {
  routes: TransportationRoute[];
  origin: Location;
  destination: Location;
}

export interface TransportationRoute {
  mode: 'driving' | 'walking' | 'transit' | 'cycling' | 'rideshare';
  duration: string;
  distance: string;
  cost?: string;
  steps?: string[];
  departureTime?: string;
  arrivalTime?: string;
  carbonFootprint?: string;
  details?: any;
}

// Quick Actions Types
export interface QuickActionsData {
  actions: QuickAction[];
}

export interface QuickAction {
  id: string;
  label: string;
  type: 'directions' | 'call' | 'website' | 'save' | 'share' | 'book';
  data: any;
  icon?: string;
}

// WebSocket Types
export interface WebSocketMessage {
  type: 'message' | 'typing' | 'status' | 'error';
  data: any;
}

export interface TypingStatus {
  isTyping: boolean;
  userId?: string;
}

// Chat Store Types
export interface ChatState {
  messages: Message[];
  isLoading: boolean;
  isTyping: boolean;
  connectionStatus: 'connected' | 'disconnected' | 'connecting' | 'error';
  error?: string;
}

export interface ChatActions {
  sendMessage: (content: string) => void;
  addMessage: (message: Message) => void;
  updateMessage: (id: string, updates: Partial<Message>) => void;
  clearMessages: () => void;
  setTyping: (isTyping: boolean) => void;
  setConnectionStatus: (status: ChatState['connectionStatus']) => void;
  setError: (error?: string) => void;
}

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}

// Tool Call Types (matching backend)
export interface ToolCall {
  name: string;
  parameters: Record<string, any>;
}

export interface ToolResult {
  toolName: string;
  result: any;
  error?: string;
}