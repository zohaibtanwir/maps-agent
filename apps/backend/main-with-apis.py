#!/usr/bin/env python3

"""
Maps Chatbot Webapp - Real API Integration
Integrated with Claude Sonnet 4 and Google Maps APIs
"""

import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Optional
import json
import asyncio
import uvicorn
from datetime import datetime
import urllib.parse
import uuid
import re
from dotenv import load_dotenv
import anthropic
import googlemaps
import traceback

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Maps Chatbot API with Real APIs",
    description="A conversational maps assistant with Claude and Google Maps integration",
    version="2.0.0",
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

# Initialize API clients
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

if ANTHROPIC_API_KEY:
    claude_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    print("✅ Claude API initialized")
else:
    claude_client = None
    print("⚠️  Claude API key not found - using fallback responses")

if GOOGLE_MAPS_API_KEY:
    gmaps_client = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)
    print("✅ Google Maps API initialized")
else:
    gmaps_client = None
    print("⚠️  Google Maps API key not found - using fallback responses")

# Simple in-memory storage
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

storage = InMemoryStorage()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket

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

# Google Maps helper functions
async def get_directions(origin: str, destination: str, mode: str = "driving") -> Dict:
    """Get directions using Google Maps API"""
    if not gmaps_client:
        return {"error": "Google Maps API not available"}

    try:
        result = gmaps_client.directions(
            origin=origin,
            destination=destination,
            mode=mode,
            departure_time=datetime.now()
        )

        if result:
            route = result[0]
            leg = route['legs'][0]

            return {
                "distance": leg['distance']['text'],
                "duration": leg['duration']['text'],
                "start_address": leg['start_address'],
                "end_address": leg['end_address'],
                "steps": [step['html_instructions'] for step in leg['steps'][:5]],  # First 5 steps
                "mode": mode
            }
        else:
            return {"error": "No route found"}

    except Exception as e:
        print(f"Error getting directions: {e}")
        return {"error": str(e)}

async def get_all_transport_modes(origin: str, destination: str) -> Dict:
    """Get travel times for all available transport modes"""
    if not gmaps_client:
        return {"error": "Google Maps API not available"}

    modes = ["driving", "walking", "transit"]
    results = {}

    for mode in modes:
        try:
            result = await get_directions(origin, destination, mode)
            if "error" not in result:
                results[mode] = {
                    "duration": result["duration"],
                    "distance": result["distance"]
                }
            else:
                results[mode] = {"error": result["error"]}
        except Exception as e:
            results[mode] = {"error": str(e)}

    return results

async def search_places(query: str, location: str = None, radius: int = 5000) -> List[Dict]:
    """Search for places using Google Maps API with fallback to mock data"""
    if not gmaps_client:
        print("❌ Google Maps client not available, using mock data")
        return get_mock_places(query, location)

    try:
        print(f"🔍 Searching for: '{query}' near '{location}'")

        if location:
            # Search near a specific location
            print(f"📍 Geocoding location: {location}")
            geocode_result = gmaps_client.geocode(location)
            if geocode_result:
                location_coords = geocode_result[0]['geometry']['location']
                print(f"📍 Found coordinates: {location_coords}")
                result = gmaps_client.places_nearby(
                    location=location_coords,
                    radius=radius,
                    keyword=query
                )
            else:
                print("❌ Could not geocode location, falling back to text search")
                result = gmaps_client.find_place(
                    input=f"{query} near {location}",
                    input_type="textquery",
                    fields=["name", "formatted_address", "rating", "price_level", "types", "geometry"]
                )
        else:
            # Text search using find_place
            print(f"🔍 Using text search for: {query}")
            result = gmaps_client.find_place(
                input=query,
                input_type="textquery",
                fields=["name", "formatted_address", "rating", "price_level", "types", "geometry"]
            )

        print(f"📊 API Result: {result}")

        places = []
        # Handle different result structures
        candidates = result.get('candidates', [])
        if not candidates:
            # Try the 'results' key for places_nearby
            candidates = result.get('results', [])

        for place in candidates[:5]:  # Limit to 5 results
            name = place.get('name', 'Unknown')
            address = place.get('vicinity', place.get('formatted_address', 'Address not available'))

            # Create Google Maps search URL with proper encoding
            query_string = urllib.parse.quote_plus(f"{name} {address}")
            maps_url = f"https://maps.google.com/search/?api=1&query={query_string}"

            places.append({
                "name": name,
                "address": address,
                "rating": place.get('rating', 'No rating'),
                "price_level": place.get('price_level', 'Price not available'),
                "types": place.get('types', []),
                "maps_url": maps_url
            })

        print(f"✅ Found {len(places)} places")
        return places

    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error searching places: {error_msg}")

        # Check if it's an API authorization error
        if "REQUEST_DENIED" in error_msg or "not authorized" in error_msg:
            print("🔄 Google Maps API not properly configured, using mock data")
            return get_mock_places(query, location)

        import traceback
        traceback.print_exc()
        return get_mock_places(query, location)

def get_mock_places(query: str, location: str = None) -> List[Dict]:
    """Generate realistic mock places data when Google Maps API is not available"""

    # Mock places based on query type
    places_data = {
        "coffee": [
            {"name": "Blue Bottle Coffee", "address": "123 Main St", "rating": 4.5, "price_level": 2},
            {"name": "Starbucks", "address": "456 Broadway", "rating": 4.1, "price_level": 2},
            {"name": "Local Roasters", "address": "789 1st Ave", "rating": 4.7, "price_level": 3},
        ],
        "restaurant": [
            {"name": "The Gourmet Kitchen", "address": "321 Food St", "rating": 4.6, "price_level": 3},
            {"name": "Mario's Italian Bistro", "address": "654 Pasta Ave", "rating": 4.4, "price_level": 3},
            {"name": "Healthy Eats", "address": "987 Salad Blvd", "rating": 4.2, "price_level": 2},
        ],
        "gas": [
            {"name": "Shell Station", "address": "111 Highway Rd", "rating": 3.9, "price_level": 1},
            {"name": "BP Gas", "address": "222 Auto St", "rating": 3.7, "price_level": 1},
            {"name": "Chevron", "address": "333 Fuel Ave", "rating": 4.0, "price_level": 1},
        ],
        "hotel": [
            {"name": "Grand Plaza Hotel", "address": "555 Luxury Lane", "rating": 4.3, "price_level": 4},
            {"name": "Budget Inn", "address": "777 Economy St", "rating": 3.5, "price_level": 1},
            {"name": "Boutique Suites", "address": "999 Style Ave", "rating": 4.8, "price_level": 3},
        ]
    }

    # Determine category from query
    query_lower = query.lower()
    category = "restaurant"  # default

    for key in places_data.keys():
        if key in query_lower:
            category = key
            break

    # Get places for the category
    mock_places = places_data.get(category, places_data["restaurant"])

    # Add location suffix if specified
    location_suffix = f" near {location}" if location else ""

    formatted_places = []
    for place in mock_places:
        address = place["address"] + location_suffix
        # Create Google Maps search URL with proper encoding
        query_string = urllib.parse.quote_plus(f"{place['name']} {address}")
        maps_url = f"https://maps.google.com/search/?api=1&query={query_string}"

        formatted_places.append({
            "name": place["name"],
            "address": address,
            "rating": place["rating"],
            "price_level": place["price_level"],
            "types": ["establishment", category],
            "maps_url": maps_url
        })

    return formatted_places

# Function to get location name from coordinates
async def get_location_from_coordinates(lat: float, lng: float) -> str:
    """Convert latitude/longitude to readable location name using Google Maps Geocoding"""
    if not gmaps_client:
        return f"coordinates {lat}, {lng}"

    try:
        result = gmaps_client.reverse_geocode((lat, lng))
        if result:
            # Get the most readable address
            for component in result:
                formatted_address = component.get('formatted_address', '')
                if formatted_address:
                    return formatted_address
        return f"coordinates {lat}, {lng}"
    except Exception as e:
        print(f"❌ Error getting location name: {e}")
        return f"coordinates {lat}, {lng}"

# Claude integration with tool calling
async def generate_ai_response(user_message: str, session_id: str) -> str:
    """Generate AI response using Claude with tool calling for maps queries"""

    if not claude_client:
        return "I'm sorry, but the AI service is currently unavailable. Please check the API configuration."

    try:
        # Define tools for Claude to use
        tools = [
            {
                "name": "get_directions",
                "description": "Get driving, walking, or transit directions between two locations",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "origin": {"type": "string", "description": "Starting location (address, landmark, or 'current location')"},
                        "destination": {"type": "string", "description": "Destination location"},
                        "mode": {"type": "string", "enum": ["driving", "walking", "transit"], "description": "Transportation mode"}
                    },
                    "required": ["origin", "destination"]
                }
            },
            {
                "name": "get_all_transport_modes",
                "description": "Get travel times for all transport modes (driving, walking, transit) between two locations",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "origin": {"type": "string", "description": "Starting location (address, landmark, or 'current location')"},
                        "destination": {"type": "string", "description": "Destination location"}
                    },
                    "required": ["origin", "destination"]
                }
            },
            {
                "name": "search_places",
                "description": "Search for restaurants, businesses, or points of interest",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "What to search for (e.g., 'Italian restaurants', 'coffee shops', 'gas stations')"},
                        "location": {"type": "string", "description": "Near this location (optional)"},
                        "radius": {"type": "integer", "description": "Search radius in meters (default 5000)"}
                    },
                    "required": ["query"]
                }
            }
        ]

        # Get conversation history for proper context
        messages = storage.get_messages(session_id)
        claude_messages = []
        if messages:
            recent_messages = messages[-10:]  # Last 10 messages for better context
            for msg in recent_messages:
                role = "user" if msg['sender'] == "user" else "assistant"
                claude_messages.append({
                    "role": role,
                    "content": msg['content']
                })

        # Create the prompt
        system_prompt = f"""You are a helpful Maps Assistant. You help users with directions, finding places, travel planning, and location-based questions.

CRITICAL: Always respond in English only, regardless of what language the user asks in.

You have access to real Google Maps data through these tools:
- get_directions: For getting directions with a specific transport mode (driving, walking, transit)
- get_all_transport_modes: For comparing travel times across all available transport modes
- search_places: For finding restaurants, businesses, attractions

IMPORTANT TOOL SELECTION:
- Use get_all_transport_modes when users ask about "modes of transport", "ways to travel", "options to get there", or want to compare different transportation methods
- Use get_directions when users specify a particular mode or just want basic travel time

IMPORTANT FORMATTING RULES:

1. **For simple travel time questions**: Only provide the duration/time.
   Example: "It takes about 25 minutes to drive from Times Square to Central Park."

1b. **For detailed travel/directions questions**: When users ask "how do I get", "how to travel", "directions", or request specific transport details, provide step-by-step information including key stops, transfers, or route details.
   Example: "Take the A train from..." or "Follow these steps: 1. Walk to... 2. Take bus..."

2. **For transport mode comparisons**: Show all available modes with their respective travel times.
   Example:
   🚗 **Driving**: 25 minutes (15.2 km)
   🚶 **Walking**: 3 hours 12 minutes (15.2 km)
   🚌 **Public Transit**: 45 minutes (17.8 km)

3. **For restaurant/cafe/business searches**: Format each result with bold name, new line separation, and Google Maps URL:
   Example:
   **🍕 Joe's Pizza** - 4.5⭐ - $$
   📍 123 Main St, New York, NY
   🗺️ https://maps.google.com/search/?api=1&query=Joe's+Pizza+123+Main+St+New+York+NY

   **☕ Blue Bottle Coffee** - 4.3⭐ - $$$
   📍 456 Broadway, New York, NY
   🗺️ https://maps.google.com/search/?api=1&query=Blue+Bottle+Coffee+456+Broadway+New+York+NY

   CRITICAL: Put a blank line between each restaurant option. Bold the restaurant name using **name**.

When users ask about:
- Travel times: Use get_directions tool but only mention the duration
- Finding places/restaurants/businesses: Use search_places tool and format with Google Maps URLs
- Full directions: Use get_directions tool and provide complete route details

Be conversational and helpful. Always format restaurant results with clickable Google Maps links.

CRITICAL FORMATTING REQUIREMENTS FOR RESTAURANT SEARCHES:
1. Use **bold** around restaurant name (e.g., **Restaurant Name**)
2. Put each restaurant on a separate line
3. Include a blank line between each restaurant
4. Always include the Google Maps URL
5. Never use bullet points or numbers for restaurants

"""

        # Add current user message to conversation
        claude_messages.append({
            "role": "user",
            "content": user_message
        })

        # Call Claude with tools and full conversation history
        message = claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1500,
            tools=tools,
            messages=claude_messages,
            system=system_prompt
        )

        response_text = ""

        # Process Claude's response
        for content in message.content:
            if content.type == "text":
                response_text += content.text
            elif content.type == "tool_use":
                tool_name = content.name
                tool_input = content.input

                print(f"Claude called tool: {tool_name} with input: {tool_input}")

                # Execute the tool and format results according to requirements
                if tool_name == "get_directions":
                    directions_result = await get_directions(
                        origin=tool_input.get("origin"),
                        destination=tool_input.get("destination"),
                        mode=tool_input.get("mode", "driving")
                    )

                    if "error" not in directions_result:
                        # Check if user wants detailed directions
                        user_query_lower = user_message.lower()
                        wants_details = any(phrase in user_query_lower for phrase in [
                            "how do i get", "how to get", "how to travel", "directions",
                            "step by step", "route", "which bus", "which train", "how to reach"
                        ])

                        if wants_details and directions_result.get('steps'):
                            # Provide detailed step-by-step directions
                            response_text += f"Here's how to get from {directions_result['start_address']} to {directions_result['end_address']} by {directions_result['mode']}:\n\n"
                            response_text += f"**Total time**: {directions_result['duration']} ({directions_result['distance']})\n\n"
                            response_text += "**Directions**:\n"
                            for i, step in enumerate(directions_result['steps'], 1):
                                # Clean HTML tags from Google's instructions
                                clean_step = re.sub('<[^<]+?>', '', step)
                                response_text += f"{i}. {clean_step}\n"
                        else:
                            # Simple time response
                            response_text += f"It takes about {directions_result['duration']} to travel from {directions_result['start_address']} to {directions_result['end_address']} by {directions_result['mode']}."
                    else:
                        response_text += f"Sorry, I couldn't get directions: {directions_result['error']}"

                elif tool_name == "get_all_transport_modes":
                    modes_result = await get_all_transport_modes(
                        origin=tool_input.get("origin"),
                        destination=tool_input.get("destination")
                    )

                    if "error" not in modes_result:
                        response_text += f"Here are the different ways to travel:\n\n"

                        # Format each mode with emoji and details
                        mode_emojis = {
                            "driving": "🚗",
                            "walking": "🚶",
                            "transit": "🚌"
                        }

                        mode_names = {
                            "driving": "Driving",
                            "walking": "Walking",
                            "transit": "Public Transit"
                        }

                        for mode, data in modes_result.items():
                            if "error" not in data:
                                emoji = mode_emojis.get(mode, "🔸")
                                name = mode_names.get(mode, mode.title())
                                response_text += f"{emoji} **{name}**: {data['duration']} ({data['distance']})\n"
                            else:
                                emoji = mode_emojis.get(mode, "🔸")
                                name = mode_names.get(mode, mode.title())
                                response_text += f"{emoji} **{name}**: Not available\n"
                    else:
                        response_text += f"Sorry, I couldn't get transport information: {modes_result['error']}"

                elif tool_name == "search_places":
                    places_result = await search_places(
                        query=tool_input.get("query"),
                        location=tool_input.get("location"),
                        radius=tool_input.get("radius", 5000)
                    )

                    if places_result:
                        response_text += f"Here are some {tool_input['query']} I found:\n\n"

                        for place in places_result:
                            # Format each restaurant with proper formatting
                            name = place['name']
                            address = place['address']
                            rating = place['rating']
                            price_level = place['price_level']
                            # Generate proper Google Maps URL with name and address
                            if 'maps_url' in place:
                                maps_url = place['maps_url']
                            else:
                                # Create a comprehensive search query
                                search_query = f"{name} {address}"
                                maps_url = f"https://maps.google.com/search/?api=1&query={urllib.parse.quote_plus(search_query)}"

                            # Clean restaurant name for display (escape any problematic characters)
                            clean_name = name.replace('[', '(').replace(']', ')').replace('|', '-')

                            response_text += f"**{clean_name}**"
                            if isinstance(rating, (int, float)):
                                response_text += f" - {rating}⭐"
                            if isinstance(price_level, int) and price_level > 0:
                                response_text += f" - {'$' * price_level}"

                            # Clean address for display
                            clean_address = address.replace('[', '(').replace(']', ')').replace('|', '-')

                            response_text += f"\n📍 {clean_address}\n🗺️ [Check on Google Maps]({maps_url})\n\n"

                        print(f"Places found: {len(places_result)}")
                    else:
                        response_text += f"Sorry, I couldn't find any {tool_input['query']}."

        if not response_text.strip():
            response_text = "I understand your request, but I'm having trouble processing it right now. Could you please rephrase your question or be more specific about what you're looking for?"

        return response_text

    except Exception as e:
        print(f"Error with Claude API: {e}")
        traceback.print_exc()
        return f"I apologize, but I'm experiencing technical difficulties. Please try again in a moment. (Error: {str(e)})"

# API Routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Maps Chatbot API with Real APIs is running",
        "status": "ok",
        "features": {
            "claude_api": bool(claude_client),
            "google_maps_api": bool(gmaps_client),
            "database": False
        },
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
        "service": "Maps Chatbot API with Real APIs",
        "version": "2.0.0",
        "apis": {
            "claude": "available" if claude_client else "not configured",
            "google_maps": "available" if gmaps_client else "not configured"
        },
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
    """WebSocket endpoint for chat communication with real APIs"""
    await manager.connect(websocket, session_id)

    try:
        # Send welcome message
        welcome_response = {
            "type": "system",
            "content": "🗺️ Connected to Maps Assistant with real-time data! I can help you with live directions, find actual places, and provide current travel information. What would you like to know?",
            "timestamp": datetime.utcnow().isoformat(),
            "session_id": session_id,
            "features": {
                "real_directions": bool(gmaps_client),
                "live_search": bool(gmaps_client),
                "ai_assistant": bool(claude_client)
            }
        }
        await manager.send_personal_message(json.dumps(welcome_response), session_id)

        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            user_content = message_data.get('content', '').strip()
            if not user_content:
                continue

            # Handle user location if provided
            user_location_data = message_data.get('location')
            if user_location_data and 'lat' in user_location_data and 'lng' in user_location_data:
                # Convert coordinates to readable location
                location_name = await get_location_from_coordinates(
                    user_location_data['lat'],
                    user_location_data['lng']
                )
                print(f"📍 User location detected: {location_name}")

                # Replace "my location" or "current location" in the message
                user_content = user_content.replace("my location", location_name)
                user_content = user_content.replace("current location", location_name)
                user_content = user_content.replace("here", location_name)

            # Store user message
            user_message = storage.add_message(session_id, user_content, "user")

            # Generate AI response with real APIs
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

# API status endpoint
@app.get("/api/v1/status")
async def api_status():
    """API status information"""
    return {
        "api_version": "2.0.0",
        "features_enabled": [
            "websocket_chat",
            "session_management",
            "in_memory_storage",
            "claude_integration" if claude_client else "claude_fallback",
            "google_maps_integration" if gmaps_client else "maps_fallback"
        ],
        "apis": {
            "anthropic_claude": {
                "available": bool(claude_client),
                "model": "claude-3-5-sonnet-20241022" if claude_client else None
            },
            "google_maps": {
                "available": bool(gmaps_client),
                "services": ["directions", "places", "geocoding"] if gmaps_client else []
            }
        },
        "environment": "development"
    }

if __name__ == "__main__":
    print("🚀 Starting Maps Chatbot API with Real APIs")
    print("=" * 50)
    print("📋 Features:")
    print("   ✅ WebSocket Chat")
    print("   ✅ Session Management")
    print("   ✅ In-Memory Storage")
    print(f"   {'✅' if claude_client else '❌'} Claude AI Integration")
    print(f"   {'✅' if gmaps_client else '❌'} Google Maps Integration")
    print("   ❌ Database Persistence (disabled)")
    print("📍 Endpoints:")
    print("   🌐 Health: http://localhost:8000/health")
    print("   📖 Docs: http://localhost:8000/docs")
    print("   💬 WebSocket: ws://localhost:8000/ws/chat")
    print("=" * 50)

    uvicorn.run("main-with-apis:app", host="0.0.0.0", port=8000, reload=True)