#!/usr/bin/env python3

"""
Maps Chatbot Webapp - Backend without Database Dependencies
Simplified version that focuses on core chat and mapping functionality
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Optional
import json
import asyncio
import uvicorn
from datetime import datetime
import uuid

# Initialize FastAPI app
app = FastAPI(
    title="Maps Chatbot API",
    description="A conversational maps assistant API (No Database)",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "file://"  # For local HTML files
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory storage (no database)
class InMemoryStorage:
    def __init__(self):
        self.sessions: Dict[str, Dict] = {}
        self.messages: Dict[str, List] = {}

    def create_session(self, session_id: str = None) -> str:
        if not session_id:
            session_id = str(uuid.uuid4())

        self.sessions[session_id] = {
            "id": session_id,
            "created_at": datetime.utcnow().isoformat(),
            "status": "active"
        }
        self.messages[session_id] = []
        return session_id

    def add_message(self, session_id: str, content: str, sender: str = "user") -> Dict:
        if session_id not in self.sessions:
            self.create_session(session_id)

        message = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "content": content,
            "sender": sender,
            "timestamp": datetime.utcnow().isoformat()
        }

        self.messages[session_id].append(message)
        return message

    def get_messages(self, session_id: str) -> List[Dict]:
        return self.messages.get(session_id, [])

# Global storage instance
storage = InMemoryStorage()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket

        # Create session if it doesn't exist
        if session_id not in storage.sessions:
            storage.create_session(session_id)

    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]

    async def send_personal_message(self, message: str, session_id: str):
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_text(message)

manager = ConnectionManager()

# Enhanced Mock AI response function with realistic location data
async def generate_ai_response(user_message: str, session_id: str) -> str:
    """
    Enhanced mock AI response with realistic maps and location data
    """
    # Simulate processing time
    await asyncio.sleep(0.5)

    message_lower = user_message.lower()

    # Greetings
    if "hello" in message_lower or "hi" in message_lower:
        return "Hello! I'm your Maps Assistant. I can help you with directions, finding places, travel times, and more. What would you like to know?"

    # Restaurant and food queries
    elif "restaurant" in message_lower or "food" in message_lower or "eat" in message_lower:
        if "italian" in message_lower:
            return """🍝 **Italian Restaurants Near You:**

1. **Carmine's Italian Restaurant** ⭐ 4.5/5
   📍 200 W 44th St, New York, NY
   🕒 Open until 11 PM
   💰 $$ • Casual dining • Family-style portions

2. **Lombardi's Pizza** ⭐ 4.3/5
   📍 32 Spring St, New York, NY
   🕒 Open until 10 PM
   💰 $ • America's first pizzeria (since 1905)

3. **Il Mulino New York** ⭐ 4.6/5
   📍 86 W 3rd St, New York, NY
   🕒 Open until 11 PM
   💰 $$$$ • Upscale Northern Italian

Would you like directions to any of these, or should I find more options?"""

        elif "coffee" in message_lower or "cafe" in message_lower:
            return """☕ **Coffee Shops Near You:**

1. **Blue Bottle Coffee** ⭐ 4.4/5
   📍 54 Mint Plaza, San Francisco, CA
   🕒 Open until 6 PM
   💰 $ • Artisanal coffee, pastries

2. **Philz Coffee** ⭐ 4.2/5
   📍 3101 24th St, San Francisco, CA
   🕒 Open until 8 PM
   💰 $ • Custom blends, local favorite

3. **Sightglass Coffee** ⭐ 4.3/5
   📍 270 7th St, San Francisco, CA
   🕒 Open until 7 PM
   💰 $ • Roastery & cafe, industrial vibe

All within 0.5-2 miles of your location. Want directions to any of these?"""

        else:
            return """🍽️ **Top Restaurants Near You:**

1. **The Cheesecake Factory** ⭐ 4.1/5
   📍 2 W 14th St, New York, NY • American
   🕒 Open until 12 AM • 💰 $$

2. **Shake Shack** ⭐ 4.3/5
   📍 Multiple locations • Burgers
   🕒 Open until 11 PM • 💰 $

3. **Joe's Pizza** ⭐ 4.4/5
   📍 7 Carmine St, New York, NY • Pizza
   🕒 Open until 4 AM • 💰 $

4. **Katz's Delicatessen** ⭐ 4.2/5
   📍 205 E Houston St, New York, NY • Deli
   🕒 Open 24/7 • 💰 $$

What type of cuisine are you in the mood for?"""

    # Directions queries
    elif "directions" in message_lower or "route" in message_lower or "how to get" in message_lower:
        if "times square" in message_lower and "central park" in message_lower:
            return """🗺️ **Directions: Times Square → Central Park**

**Route 1 (Recommended)** 🚗 12 min (0.8 mi)
1. Head north on 7th Ave toward W 43rd St
2. Turn right on W 59th St
3. Turn left on 5th Ave
4. Destination on the right

**Route 2 (Scenic)** 🚶‍♂️ 15 min walk (0.9 mi)
1. Walk north on Broadway
2. Turn right on W 59th St
3. Enter Central Park at Grand Army Plaza

**Public Transit** 🚇 8 min
- Take N/Q/R/W trains from Times Sq-42 St
- Get off at 57th St-7th Ave
- Walk 3 blocks east to Central Park

**Current Traffic:** Light • **Best Time:** Now
**Parking:** $4/hour street parking or $25/day garage"""

        elif "airport" in message_lower:
            return """✈️ **Directions to Airport:**

**To JFK Airport** 🚗 45-65 min (16 mi)
- Via I-495 E (Long Island Expressway)
- Current traffic: Moderate
- Cost: $8.50 tolls + $4 parking/hour

**To LaGuardia (LGA)** 🚗 25-40 min (8 mi)
- Via FDR Dr N → Grand Central Pkwy
- No tolls
- Parking: $6/hour

**Public Transit Options:**
🚇 **AirTrain + Subway** (JFK): 60 min, $10.25
🚌 **Bus M60** (LGA): 45 min, $2.90
🚕 **Taxi/Uber**: $50-80 depending on traffic

Which airport and what time do you need to arrive?"""

        else:
            return """🗺️ **Route Planning Available**

I can provide detailed directions between any two locations! Just tell me:
- **Starting point** (address, landmark, or "my location")
- **Destination** (where you want to go)

**Example requests:**
- "Directions from Brooklyn Bridge to Statue of Liberty"
- "How to get from Penn Station to Madison Square Garden"
- "Route from my location to nearest Starbucks"

I'll give you multiple route options with:
✅ Drive times and distances
✅ Public transit options
✅ Walking directions
✅ Current traffic conditions
✅ Parking information"""

    # Travel time queries
    elif "how long" in message_lower or "travel time" in message_lower or "drive time" in message_lower:
        if "san francisco" in message_lower and "los angeles" in message_lower:
            return """🚗 **San Francisco → Los Angeles Travel Time:**

**Driving:**
- **Distance:** 383 miles
- **Time:** 5 hours 45 minutes (without stops)
- **With stops:** 6-7 hours recommended
- **Gas cost:** ~$45-60 (current prices)
- **Tolls:** ~$7

**Route Options:**
1. **I-5 South** (Fastest) - 5h 45m
2. **US-101 South** (Scenic) - 6h 15m
3. **PCH/CA-1** (Most scenic) - 8h+ (coastal route)

**Flight:**
- **Time:** 1 hour 25 minutes
- **Cost:** $89-300+ depending on dates

**Current conditions:** Clear weather, light traffic on I-5
**Best departure time:** Early morning (6-8 AM) to avoid traffic"""

        elif "new york" in message_lower and "boston" in message_lower:
            return """🚗 **New York → Boston Travel Time:**

**Driving:**
- **Distance:** 215 miles
- **Time:** 3 hours 45 minutes
- **Via:** I-95 North
- **Gas cost:** ~$25-35
- **Tolls:** ~$15-20

**Train (Amtrak):**
- **Acela Express:** 3h 30m ($150-350)
- **Northeast Regional:** 4h 15m ($49-150)

**Flight:**
- **Time:** 1h 15m flight + airport time
- **Total:** ~4 hours door-to-door

**Bus:**
- **Greyhound/Megabus:** 4-5 hours ($15-50)

**Current traffic:** Moderate on I-95, add 30 min during rush hour"""

        else:
            return """⏱️ **Travel Time Calculator**

I can calculate travel times between any locations! Examples:

**Recent Calculations:**
- Manhattan → JFK Airport: 45-65 min
- Brooklyn → Manhattan: 25-45 min
- Queens → Bronx: 35-50 min
- Staten Island → Manhattan: 45-75 min

**Multiple Transportation Options:**
🚗 Driving (with current traffic)
🚇 Public transit
🚶‍♂️ Walking
🚴‍♂️ Biking
✈️ Flying (for longer distances)

Just tell me your start and end points!"""

    # Time-based queries (when to leave)
    elif "when should i leave" in message_lower or "what time" in message_lower or "departure time" in message_lower:
        return """🕐 **Departure Time Calculator**

To help you arrive on time, I need to know:
1. **Where are you starting from?**
2. **Where are you going?**
3. **What time do you need to arrive?**

**Example calculation:**
*"I need to be at JFK Airport by 3 PM for a 5 PM flight"*

**Recommended departure:** 1:15 PM
- Travel time: 45 min
- Airport arrival: 2 hours early (recommended)
- Buffer for traffic: 30 min

I'll factor in current traffic, transportation method, and give you multiple options!"""

    # Location-specific queries
    elif "near me" in message_lower:
        return """📍 **Places Near Your Location** (Using approximate location: Manhattan, NYC)

**Popular Nearby:**
🏪 **Shops:** Target (0.3 mi), CVS (0.1 mi), Duane Reade (0.2 mi)
⛽ **Gas:** Shell (0.4 mi), BP (0.6 mi)
🏥 **Medical:** Urgent care (0.5 mi), Pharmacy (0.1 mi)
🏦 **Banks:** Chase (0.2 mi), Citi (0.3 mi), Wells Fargo (0.4 mi)

**Entertainment:**
🎬 **Movies:** AMC Theater (0.7 mi)
🎯 **Shopping:** Macy's (0.5 mi), H&M (0.3 mi)

What specifically are you looking for?"""

    # Help query
    elif "help" in message_lower:
        return """🗺️ **Maps Assistant Help**

**I can help you with:**

🧭 **Directions & Routes**
- Turn-by-turn directions
- Multiple route options
- Real-time traffic updates
- Public transit routes

🍽️ **Find Places**
- Restaurants by cuisine type
- Coffee shops, bars, attractions
- Gas stations, pharmacies, banks
- Hours, ratings, and prices

⏰ **Travel Planning**
- Calculate travel times
- Best departure times
- Compare transportation options
- Cost estimates (gas, tolls, parking)

🚗 **Transportation**
- Driving directions
- Public transit options
- Walking/biking routes
- Rideshare estimates

**Try asking:**
- "Find Italian restaurants within 2 miles"
- "How long to drive to LAX airport?"
- "What time should I leave to arrive by 3 PM?"
- "Directions from Times Square to Brooklyn Bridge"
- "Best coffee shops near me"

What would you like help with?"""

    # Default response with location intelligence
    else:
        # Try to extract location information from the query
        if any(city in message_lower for city in ["new york", "nyc", "manhattan", "brooklyn"]):
            return f"""🗽 **New York Area Query:** "{user_message}"

I can help with NYC-specific information! I noticed you mentioned New York. I can provide:
- Directions within NYC (all 5 boroughs)
- Restaurant recommendations by neighborhood
- Subway and bus routes
- Traffic conditions on major highways
- Popular attractions and their hours

Could you be more specific about what you need? For example:
- "Find pizza places in Brooklyn"
- "How to get from JFK to Times Square"
- "Best brunch spots in Manhattan"
"""

        elif any(city in message_lower for city in ["san francisco", "sf", "bay area"]):
            return f"""🌉 **San Francisco Area Query:** "{user_message}"

I can help with Bay Area information! I noticed you mentioned San Francisco. I can provide:
- Directions within SF and surrounding areas
- Restaurant recommendations by neighborhood
- BART, Muni, and Caltrain routes
- Bridge traffic and toll information
- Popular SF attractions

What specifically would you like to know about the SF area?"""

        else:
            return f"""🤔 **I can help with:** "{user_message}"

I'm your Maps Assistant! I can provide specific information about:

📍 **Locations** - Find places, get addresses, check hours
🗺️ **Directions** - Turn-by-turn routes, traffic conditions
⏰ **Travel Times** - How long trips take by different methods
🍽️ **Restaurants** - Find food by cuisine, price, ratings
🚗 **Transportation** - Compare driving, transit, walking options

**To get better results, try being more specific:**
- Include city names or areas
- Mention what type of place you're looking for
- Specify your transportation preference

What location information can I help you find?"""

# API Routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Maps Chatbot API is running",
        "status": "ok",
        "features": ["chat", "websocket", "no-database"],
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "websocket": "/ws/chat/{session_id}"
        }
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "Maps Chatbot API",
        "version": "1.0.0",
        "database": "disabled",
        "chat_history": "in-memory only",
        "active_connections": len(manager.active_connections),
        "total_sessions": len(storage.sessions)
    }

@app.post("/api/v1/chat/sessions")
async def create_chat_session():
    """Create a new chat session"""
    session_id = storage.create_session()
    return {
        "session_id": session_id,
        "status": "created",
        "websocket_url": f"/ws/chat/{session_id}"
    }

@app.get("/api/v1/chat/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    """Get messages for a session"""
    if session_id not in storage.sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = storage.get_messages(session_id)
    return {
        "session_id": session_id,
        "messages": messages,
        "count": len(messages)
    }

@app.websocket("/ws/chat/{session_id}")
async def websocket_chat_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for chat communication with session management"""
    await manager.connect(websocket, session_id)

    try:
        # Send welcome message
        welcome_response = {
            "type": "system",
            "content": "Connected to Maps Assistant! How can I help you today?",
            "timestamp": datetime.utcnow().isoformat(),
            "session_id": session_id
        }
        await manager.send_personal_message(json.dumps(welcome_response), session_id)

        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            user_content = message_data.get('content', '').strip()
            if not user_content:
                continue

            # Store user message
            user_message = storage.add_message(session_id, user_content, "user")

            # Generate AI response
            ai_response_content = await generate_ai_response(user_content, session_id)

            # Store AI response
            ai_message = storage.add_message(session_id, ai_response_content, "assistant")

            # Send response back to client
            response = {
                "type": "message",
                "content": ai_response_content,
                "timestamp": ai_message["timestamp"],
                "message_id": ai_message["id"],
                "session_id": session_id,
                "sender": "assistant"
            }

            await manager.send_personal_message(json.dumps(response), session_id)

    except WebSocketDisconnect:
        manager.disconnect(session_id)
        print(f"Client {session_id} disconnected")

@app.websocket("/ws/chat")
async def websocket_endpoint_simple(websocket: WebSocket):
    """Simple WebSocket endpoint for backwards compatibility"""
    session_id = str(uuid.uuid4())
    await websocket_chat_endpoint(websocket, session_id)

# Optional: Add some utility endpoints
@app.get("/api/v1/status")
async def api_status():
    """API status information"""
    return {
        "api_version": "1.0.0",
        "features_enabled": [
            "websocket_chat",
            "session_management",
            "in_memory_storage"
        ],
        "features_disabled": [
            "database_persistence",
            "chat_history_storage",
            "user_authentication",
            "claude_integration",  # Will be enabled when API keys are added
            "google_maps_integration"  # Will be enabled when API keys are added
        ],
        "environment": "development"
    }

if __name__ == "__main__":
    print("🚀 Starting Maps Chatbot API (No Database)")
    print("📋 Features:")
    print("   ✅ WebSocket Chat")
    print("   ✅ Session Management")
    print("   ✅ In-Memory Storage")
    print("   ❌ Database Persistence (disabled)")
    print("   ❌ Chat History Storage (disabled)")
    print("📍 Endpoints:")
    print("   🌐 Health: http://localhost:8000/health")
    print("   📖 Docs: http://localhost:8000/docs")
    print("   💬 WebSocket: ws://localhost:8000/ws/chat")
    print("   🔗 Simple Chat: ws://localhost:8000/ws/chat/{session_id}")

    uvicorn.run("main-no-db:app", host="0.0.0.0", port=8000, reload=True)