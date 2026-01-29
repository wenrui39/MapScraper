import os
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

app = Flask(__name__)


API_KEY = os.getenv("GEOAPIFY_API_KEY") 

# --- HELPER FUNCTIONS ---
def get_coordinates(address):
    url = "https://api.geoapify.com/v1/geocode/search"
    params = {"text": address, "apiKey": API_KEY, "limit": 1}
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200 and response.json()['features']:
            coords = response.json()['features'][0]['geometry']['coordinates']
            return coords[1], coords[0]  # (lat, lon)
    except Exception as e:
        print(f"Geocoding Error: {e}")
    return None, None

def find_nearby_places(lat, lon, categories, radius_meters, limit=3):
    url = "https://api.geoapify.com/v2/places"
    params = {
        "categories": categories,
        "filter": f"circle:{lon},{lat},{radius_meters}",
        "bias": f"proximity:{lon},{lat}",
        "limit": limit,
        "apiKey": API_KEY
    }
    try:
        response = requests.get(url, params=params)
        results = []
        if response.status_code == 200:
            places = response.json().get('features', [])
            for place in places:
                props = place['properties']
                name = props.get('name', props.get('street', 'Unnamed Location'))
                distance = props.get('distance', 0)
                results.append({"name": name, "distance_meters": distance})
        return results if results else [{"name": "None found", "distance_meters": 0}]
    except Exception:
        return [{"name": "Error fetching data", "distance_meters": 0}]

# --- THE API ENDPOINT ---
@app.route('/analyze-property', methods=['POST'])
def analyze_property():
    # 1. Get address from n8n request
    data = request.json
    address = data.get('address')
    
    if not address:
        return jsonify({"error": "No address provided"}), 400

    # 2. Process Coordinates
    lat, lon = get_coordinates(address)
    if not lat:
        return jsonify({"error": "Address not found"}), 404

    # 3. Gather Data
    surroundings = {
        "Schools": find_nearby_places(lat, lon, "education.school", 3000),
        "Groceries": find_nearby_places(lat, lon, "commercial.supermarket,commercial.convenience", 2000),
        "Healthcare": find_nearby_places(lat, lon, "healthcare.hospital,healthcare.clinic", 5000),
        "PublicTransport": find_nearby_places(lat, lon, "public_transport", 1500)
    }

    # 4. Add Placeholder Data (Market/Future)
    # Since these require external research, we return structure for n8n to process or display
    response_data = {
        "address": address,
        "coordinates": {"lat": lat, "lon": lon},
        "surroundings": surroundings,
        "market_data_placeholders": {
            "demand": "Check local listings for 'Days on Market'",
            "supply": "Check local council construction permits"
        }
    }

    return jsonify(response_data)

if __name__ == '__main__':
    # Runs the server on port 5000
    app.run(host='0.0.0.0', port=5000)