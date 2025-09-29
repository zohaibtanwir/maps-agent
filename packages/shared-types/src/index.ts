// Maps and Location Types
export interface Location {
  latitude: number;
  longitude: number;
  address?: string;
  name?: string;
}

export interface Route {
  origin: Location;
  destination: Location;
  distance: string;
  duration: string;
  steps: RouteStep[];
  mode: TransportMode;
}

export interface RouteStep {
  instruction: string;
  distance: string;
  duration: string;
  location: Location;
}

export type TransportMode = 'driving' | 'walking' | 'transit' | 'cycling';

// Business and Places Types
export interface Business {
  id: string;
  name: string;
  address: string;
  location: Location;
  rating?: number;
  priceLevel?: number;
  category: string;
  cuisine?: string;
  phone?: string;
  website?: string;
  hours?: BusinessHours;
  photos?: string[];
}

export interface BusinessHours {
  open: boolean;
  hours: DayHours[];
}

export interface DayHours {
  day: string;
  open: string;
  close: string;
}

// Transportation and Cost Types
export interface TransportationOption {
  mode: TransportMode;
  duration: string;
  cost?: number;
  details: string;
}

export interface CostComparison {
  options: TransportationOption[];
  recommended?: TransportMode;
}

// Chat and Message Types
export interface ChatMessage {
  id: string;
  content: string;
  timestamp: Date;
  sender: 'user' | 'assistant';
  type: MessageType;
  metadata?: MessageMetadata;
}

export type MessageType = 'text' | 'route' | 'business' | 'cost_comparison' | 'error';

export interface MessageMetadata {
  route?: Route;
  businesses?: Business[];
  costComparison?: CostComparison;
  location?: Location;
}

// Tool Calling Types
export interface ToolCall {
  name: string;
  parameters: Record<string, any>;
}

export interface ToolResponse {
  success: boolean;
  data?: any;
  error?: string;
}

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}

// User and Session Types
export interface User {
  id: string;
  preferences?: UserPreferences;
}

export interface UserPreferences {
  preferredTransportMode?: TransportMode;
  homeLocation?: Location;
  workLocation?: Location;
  cuisinePreferences?: string[];
}

export interface ChatSession {
  id: string;
  userId?: string;
  messages: ChatMessage[];
  createdAt: Date;
  updatedAt: Date;
}

// Error Types
export interface AppError {
  code: string;
  message: string;
  details?: any;
}

// Export all types
export * from './api';
export * from './chat';
export * from './maps';
export * from './business';