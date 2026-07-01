# ruff: noqa
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("TravelBuddy MCP Server")

@mcp.tool()
def get_weather(location: str) -> str:
    """Get the current weather forecast for a given travel destination.
    
    Args:
        location: The destination city or region.
    """
    loc = location.lower()
    if "london" in loc:
        return "London: 15°C, Rainy. Showers expected throughout the day."
    elif "tokyo" in loc:
        return "Tokyo: 22°C, Clear and sunny. Great day for sightseeing."
    elif "paris" in loc:
        return "Paris: 19°C, Partly cloudy. Light breeze."
    elif "new york" in loc or "nyc" in loc:
        return "New York: 25°C, Sunny. Warm afternoon."
    elif "san francisco" in loc or "sf" in loc:
        return "San Francisco: 16°C, Foggy in the morning, clearing in the afternoon."
    else:
        return f"{location}: 20°C, Mild. Mostly sunny."

@mcp.tool()
def get_local_activities(location: str, season: str = "summer") -> list[str]:
    """Retrieve weather-appropriate sightseeing and activity recommendations.
    
    Args:
        location: The destination city or region.
        season: The season of travel (e.g. summer, winter, spring, autumn).
    """
    loc = location.lower()
    if "london" in loc:
        return ["Visit the British Museum", "Stroll in Hyde Park", "See a West End show"]
    elif "tokyo" in loc:
        return ["Explore Senso-ji Temple in Asakusa", "Visit Shinjuku Gyoen National Garden", "Shop in Akihabara"]
    elif "paris" in loc:
        return ["Climb the Eiffel Tower", "Cruise on the Seine River", "Visit the Louvre Museum"]
    else:
        return ["Check out local museums", "Explore the historic downtown", "Try local restaurants and cafes"]

@mcp.tool()
def get_packing_guidelines(location: str, expected_weather: str) -> list[str]:
    """Get customized packing guidelines based on the expected weather and destination.
    
    Args:
        location: The destination city.
        expected_weather: General weather description (e.g., rainy, hot, cold, foggy).
    """
    guidelines = ["Valid ID / Passport", "Universal travel adapter", "Comfortable walking shoes"]
    weather = expected_weather.lower()
    if "rain" in weather or "shower" in weather:
        guidelines.extend(["Umbrella", "Waterproof jacket", "Waterproof shoes"])
    elif "cold" in weather or "snow" in weather:
        guidelines.extend(["Warm coat", "Gloves and scarf", "Thermal layers"])
    elif "hot" in weather or "warm" in weather or "sunny" in weather:
        guidelines.extend(["Sunglasses", "Sunscreen", "Light cotton clothing", "Refillable water bottle"])
    elif "fog" in weather or "wind" in weather:
        guidelines.extend(["Windbreaker", "Light layers"])
    else:
        guidelines.extend(["Light jacket", "Layered clothing"])
    return guidelines

if __name__ == "__main__":
    mcp.run()
