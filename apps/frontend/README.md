# Maps Chatbot Frontend

A modern React application built with TypeScript, Tailwind CSS, and shadcn/ui that provides an intelligent conversational interface for location-based services.

## 🚀 Features

### Core Chat Interface
- **Real-time Messaging**: WebSocket-powered chat with typing indicators
- **Rich Content Support**: Interactive maps, business cards, and transportation tables
- **Message History**: Persistent conversation history with smooth scrolling
- **Mobile Responsive**: Optimized for all screen sizes

### Rich Content Components
- **Interactive Maps**: Route visualization with turn-by-turn directions
- **Business Cards**: Complete business information with ratings and quick actions
- **Transportation Tables**: Compare options across driving, transit, walking, and rideshare
- **Quick Actions**: Contextual buttons for directions, calling, and booking

### State Management
- **Zustand**: Lightweight state management for chat and UI state
- **React Query**: Server state management with caching and background updates
- **WebSocket Integration**: Real-time connection management with auto-reconnection

## 🛠️ Tech Stack

- **React 18+** with TypeScript
- **Tailwind CSS** for styling
- **shadcn/ui** component library
- **React Router** for navigation
- **Zustand** for state management
- **React Query** for server state
- **Lucide React** for icons
- **Vite** for build tooling

## 📁 Project Structure

```
src/
├── components/
│   ├── ui/              # shadcn/ui base components
│   ├── chat/            # Chat interface components
│   │   ├── ChatContainer.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── MessageInput.tsx
│   │   ├── TypingIndicator.tsx
│   │   └── RichContentDisplay.tsx
│   └── content/         # Rich content components
│       ├── MapDisplay.tsx
│       ├── BusinessCard.tsx
│       ├── TransportationTable.tsx
│       └── QuickActionButton.tsx
├── hooks/
│   ├── useChat.ts       # Chat functionality hook
│   └── useWebSocket.ts  # WebSocket connection hook
├── pages/
│   └── ChatPage.tsx     # Main chat page
├── services/
│   └── websocket.ts     # WebSocket service class
├── stores/
│   ├── chat-store.ts    # Chat state management
│   └── ui-store.ts      # UI state management
├── types/
│   └── index.ts         # TypeScript type definitions
├── lib/
│   └── utils.ts         # Utility functions
└── App.tsx              # Main application component
```

## 🚦 Getting Started

### Prerequisites
- Node.js 18+ and npm
- Backend API server running (for WebSocket connection)

### Installation

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Environment setup:**
   ```bash
   cp .env.example .env
   ```

   Update `.env` with your configuration:
   ```
   VITE_WS_URL=ws://localhost:8000/ws
   VITE_API_URL=http://localhost:8000/api
   VITE_GOOGLE_MAPS_API_KEY=your_api_key_here
   ```

3. **Start development server:**
   ```bash
   npm run dev
   ```

4. **Build for production:**
   ```bash
   npm run build
   ```

## 🧩 Component Architecture

### Chat Components

#### ChatContainer
Main wrapper component that orchestrates the entire chat experience:
- Message display with infinite scroll
- Connection status monitoring
- Error handling and retry mechanisms
- Empty state management

#### MessageBubble
Individual message display with support for:
- User and assistant message styling
- Rich content embedding
- Timestamp display
- Loading states

#### MessageInput
Advanced input component featuring:
- Real-time typing indicators
- Quick action suggestions
- Character count and validation
- Voice input support (placeholder)

#### TypingIndicator
Animated typing indicator with realistic dot animation.

### Rich Content Components

#### MapDisplay
Interactive map component (placeholder for Google Maps integration):
- Route visualization
- Marker support
- Turn-by-turn directions
- Map controls and zoom

#### BusinessCard
Comprehensive business information display:
- Photo and rating display
- Contact information
- Operating hours
- Quick action buttons

#### TransportationTable
Transportation options comparison:
- Multiple transport modes
- Cost and time comparison
- Environmental impact indicators
- Booking integration

#### QuickActionButton
Reusable action buttons with smart defaults:
- Context-aware actions
- Deep linking support
- Native integration (calls, maps)

## 🔧 State Management

### Chat Store (Zustand)
Manages all chat-related state:
- Message history
- Loading states
- Connection status
- Error handling

### UI Store (Zustand)
Handles UI preferences:
- Theme management (light/dark/system)
- Sidebar state
- Mobile menu
- Notification preferences

### WebSocket Integration
Real-time communication features:
- Auto-reconnection with exponential backoff
- Message queuing during disconnection
- Typing status synchronization
- Connection state monitoring

## 🎨 Styling System

### Tailwind CSS Configuration
- Custom color palette with CSS variables
- Dark mode support
- Responsive breakpoints
- Animation utilities

### shadcn/ui Integration
- Consistent design system
- Accessible components
- Theme-aware styling
- Customizable variants

## 🌐 WebSocket Protocol

### Message Types
```typescript
interface WebSocketMessage {
  type: 'message' | 'typing' | 'status' | 'error';
  data: any;
}
```

### Connection Management
- Automatic reconnection
- Heartbeat monitoring
- Error recovery
- Status notifications

## 📱 Responsive Design

### Breakpoints
- Mobile: 0-640px
- Tablet: 641-1024px
- Desktop: 1025px+

### Mobile Optimizations
- Touch-friendly interface
- Optimized input handling
- Swipe gestures
- Native-like experience

## ♿ Accessibility

### Features Implemented
- Semantic HTML structure
- ARIA labels and roles
- Keyboard navigation
- Focus management
- Screen reader support

## 🚀 Performance

### Optimizations
- Code splitting with React.lazy
- Image optimization
- Virtual scrolling for large message lists
- Efficient re-rendering with React.memo
- Service worker for offline support (planned)

## 🧪 Testing

### Test Structure
```bash
npm run test          # Run unit tests
npm run test:e2e      # Run end-to-end tests
npm run test:coverage # Generate coverage report
```

### Testing Strategy
- Component unit tests with React Testing Library
- Integration tests for chat flow
- E2E tests with Playwright
- Accessibility testing

## 🔧 Development

### Code Quality
- ESLint configuration
- Prettier formatting
- TypeScript strict mode
- Pre-commit hooks

### Development Scripts
```bash
npm run dev          # Start development server
npm run build        # Production build
npm run preview      # Preview production build
npm run lint         # Run ESLint
npm run type-check   # TypeScript checking
```

## 🚀 Deployment

### Build Process
1. TypeScript compilation
2. Vite production build
3. Asset optimization
4. Bundle analysis

### Environment Variables
- `VITE_WS_URL`: WebSocket server URL
- `VITE_API_URL`: REST API base URL
- `VITE_GOOGLE_MAPS_API_KEY`: Google Maps API key

## 🤝 Contributing

1. Follow the existing code style
2. Add tests for new features
3. Update documentation
4. Ensure accessibility compliance

## 📄 License

This project is part of the Maps Chatbot Webapp system.