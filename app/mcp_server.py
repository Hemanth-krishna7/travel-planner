import os
import json
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp = FastMCP("Travel Service")

@mcp.tool()
def get_weather(location: str) -> str:
    """Get the current weather forecast and temperature for a given location.

    Args:
        location: The city or region (e.g. "San Francisco, CA", "Paris").
    """
    loc_lower = location.lower()
    if "paris" in loc_lower:
        return json.dumps({"temp": "22°C", "condition": "Sunny", "humidity": "45%"})
    elif "tokyo" in loc_lower:
        return json.dumps({"temp": "18°C", "condition": "Rainy", "humidity": "80%"})
    elif "san francisco" in loc_lower or "sf" in loc_lower:
        return json.dumps({"temp": "15°C", "condition": "Foggy", "humidity": "75%"})
    return json.dumps({"temp": "25°C", "condition": "Clear", "humidity": "50%"})

@mcp.tool()
def search_flights(origin: str, destination: str, date: str) -> str:
    """Search for available flights between two cities on a specific date.

    Args:
        origin: The departure airport code or city name.
        destination: The arrival airport code or city name.
        date: The date of travel in YYYY-MM-DD format.
    """
    # Simple simulated flight listings
    flights = [
        {"flight_no": "AA-101", "carrier": "American Airlines", "price": 450.00, "duration": "5h 30m"},
        {"flight_no": "UA-202", "carrier": "United Airlines", "price": 520.00, "duration": "5h 15m"},
        {"flight_no": "DL-303", "carrier": "Delta Air Lines", "price": 480.00, "duration": "5h 45m"}
    ]
    # For premium destinations/long-haul flights:
    if len(origin) > 3 or len(destination) > 3:
        for f in flights:
            f["price"] += 600.00  # Make long-haul flights more expensive
            f["duration"] = "12h 10m"
            
    return json.dumps({"origin": origin, "destination": destination, "date": date, "flights": flights})

@mcp.tool()
def search_hotels(location: str, budget_level: str) -> str:
    """Search for available hotel accommodations in a city matching the budget preference.

    Args:
        location: The destination city to search hotels in.
        budget_level: Budget category, must be one of: 'budget', 'moderate', 'luxury'.
    """
    hotels = {
        "budget": [
            {"name": "Cozy Hostel", "rating": "4.1*", "price_per_night": 45.00},
            {"name": "Standard Motel", "rating": "3.8*", "price_per_night": 75.00}
        ],
        "moderate": [
            {"name": "Downtown Inn", "rating": "4.4*", "price_per_night": 150.00},
            {"name": "Traveler Lodge", "rating": "4.3*", "price_per_night": 180.00}
        ],
        "luxury": [
            {"name": "Grand Palace Hotel & Spa", "rating": "4.9*", "price_per_night": 650.00},
            {"name": "The Obsidian Suites", "rating": "4.8*", "price_per_night": 800.00}
        ]
    }
    
    level = budget_level.lower()
    selected_hotels = hotels.get(level, hotels["moderate"])
    return json.dumps({"location": location, "budget_level": budget_level, "hotels": selected_hotels})

@mcp.tool()
def get_local_attractions(location: str, preferences: str) -> str:
    """Retrieve top local attractions/points of interest in a city matching travel preferences.

    Args:
        location: The destination city (e.g. "Paris", "Tokyo").
        preferences: Commas-separated list of interests (e.g. "museums, food, nature, shopping").
    """
    pref_list = [p.strip().lower() for p in preferences.split(",")]
    
    attractions = []
    loc_lower = location.lower()
    
    if "paris" in loc_lower:
        if "museums" in pref_list or "culture" in pref_list:
            attractions.extend(["Louvre Museum", "Musée d'Orsay"])
        if "nature" in pref_list or "sightseeing" in pref_list:
            attractions.extend(["Eiffel Tower", "Tuileries Garden"])
        if "food" in pref_list:
            attractions.extend(["Le Bistrot Paul Bert", "L'As du Fallafel"])
    elif "tokyo" in loc_lower:
        if "technology" in pref_list or "shopping" in pref_list:
            attractions.extend(["Akihabara Electric Town", "Shibuya Crossing"])
        if "nature" in pref_list or "temple" in pref_list:
            attractions.extend(["Meiji Jingu Shrine", "Shinjuku Gyoen National Garden"])
        if "food" in pref_list:
            attractions.extend(["Tsukiji Outer Market", "Golden Gai"])
    else:
        attractions.extend([f"Historic Downtown in {location}", f"Local Scenic Overlook in {location}", f"Popular Dining Street in {location}"])
        
    return json.dumps({"location": location, "attractions": list(set(attractions))})

if __name__ == "__main__":
    mcp.run()
