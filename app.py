
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi.staticfiles import StaticFiles
import random
import time
import osmnx as ox
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
import webbrowser, os

# --- Configuration & Setup ---
app = FastAPI(title="FINDERS | WHS", version="3.0.1 (Fixed)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Map Configuration ---
# Centered precisely on Woodinville High School
MAP_CONFIG = {
    "CENTER_LAT": 47.7630,  # Optimized latitude for WHS
    "CENTER_LNG": -122.1580,  # Optimized longitude for WHS

    # 111,320 meters per degree latitude (needed for accurate geometry projection)
    "MAP_SCALE": 111320,
    "BUILDINGS": []
}
MANUAL_BUILDINGS = [
    # Add your custom buildings here
    {"name": "Gymnasium", "lat": 47.7622, "lng": -122.1580,
     "h": 32, "w": 135, "d": 95.61},
    {"name": "The Commons", "lat": 47.7630, "lng": -122.1580,
     "h": 40, "w": 150, "d": 100.5},
    {"name": "Office", "lat": 47.7635, "lng": -122.1588,
     "h": 35, "w": 40, "d": 30},
    {"name": "Acedemics Wing", "lat": 47.7640, "lng": -122.1578,
     "h": 35, "w": 90, "d": 155},
    {"name": "Library", "lat": 47.7635, "lng": -122.1572,
     "h": 30, "w": 50, "d": 60},
    {"name": "Arts Wing", "lat": 47.7622, "lng": -122.1595,
     "h": 30, "w": 100, "d": 85},
    {"name": "Weights Room", "lat": 47.7622, "lng": -122.1570,
     "h": 32, "w": 30, "d": 70},
    {"name": "E Building", "lat": 47.7643, "lng": -122.1607,
     "h": 30, "w": 50, "d": 50},
    {"name": "600s Building", "lat": 47.7612, "lng": -122.1592,
     "h": 30, "w": 70, "d": 90}
]

# Opens the website once run
#webbrowser.open('file://' + os.path.realpath(r'C:\Users\smile\OneDrive\Documents\Website Development\index.backup.html'))

# Cache to store the heavy OSM data
CACHED_BUILDING_DATA = None
CACHED_ROAD_DATA = None

# --- Mock Item Data (Unchanged) ---
# MOCK_ITEMS_DB = [
#     {
#         "id": 1, "name": "Red Nike Backpack", "category": "Bags",
#         "description": "Left near the gym bleachers.",
#         "image_url": "https://via.placeholder.com/300",
#         "latitude": 47.7622, "longitude": -122.1580, "location_label": "Main Gym",
#         "found_at": "2023-10-24T14:30:00", "is_approved": True, "similarity": 0.98
#     },
#     {
#         "id": 2, "name": "Silver Hydroflask", "category": "Water Bottles",
#         "description": "Dented on the bottom.",
#         "image_url": "https://via.placeholder.com/300",
#         "latitude": 47.7630, "longitude": -122.1580, "location_label": "The Commons",
#         "found_at": "2023-10-25T08:15:00", "is_approved": True, "similarity": 0.85
#     },
#     {
#         "id": 3, "name": "AirPods Pro Case", "category": "Electronics",
#         "description": "Found on the library desk.",
#         "image_url": "https://via.placeholder.com/300",
#         "latitude": 47.7635, "longitude": -122.1572, "location_label": "Library",
#         "found_at": "2023-10-25T12:00:00", "is_approved": True, "similarity": 0.72
#     }
# ]

MOCK_ITEMS_DB = []
# --- Models (Updated to include ROADS) ---
class ItemCreate(BaseModel):
    name: str
    category: str
    description: str
    latitude: float
    longitude: float
    location_label: str
    finder_contact: Optional[str] = None


class SearchQuery(BaseModel):
    query: str


class RoadSegment(BaseModel):
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float


class MapConfigResponse(BaseModel):
    CENTER_LAT: float
    CENTER_LNG: float
    MAP_SCALE: float
    BUILDINGS: List[Dict[str, Any]]
    ROADS: List[RoadSegment]


# --- CORE LOGIC: Fetch Real Buildings ---
# --- CORE LOGIC: Fetch Real Buildings (FIXED) ---
# --- CORE LOGIC: Fetch Real Buildings (FIXED with Filtering) ---
def get_building_data_for_frontend():
    global CACHED_BUILDING_DATA
    if CACHED_BUILDING_DATA:
        print("Returning cached building data...")
        return CACHED_BUILDING_DATA

    try:
        print("Fetching fresh building data from OSMnx...")
        point = (MAP_CONFIG["CENTER_LAT"], MAP_CONFIG["CENTER_LNG"])

        # 1. Fetch buildings within 800m radius
        tags = {"building": ["yes", "school", "university", "house", "apartments", "retail", "public", "industrial"]}
        # Using a slightly less strict set of tags often yields better quality data
        gdf = ox.features_from_point(point, tags=tags, dist=800)

        # 2. **CRITICAL FILTERING:** Remove unhelpful entries early
        # Filter out multi-geometries that are often complex and poorly defined
        gdf = gdf[gdf.geometry.geom_type.isin(['Polygon', 'MultiPolygon'])]
        # Drop entries where size calculation might fail
        gdf = gdf.dropna(subset=['geometry'])

        # 3. Project to UTM (meters) to get accurate width/depth
        gdf_proj = gdf.to_crs(gdf.estimate_utm_crs())
        buildings_list = []
        DEFAULT_HEIGHT = 12.0
        VISUAL_SCALE_FACTOR = 3.0

        for _, row in gdf_proj.iterrows():
            if row.geometry is None: continue

            poly = row.geometry
            if isinstance(poly, MultiPolygon):
                # Take the largest polygon in a MultiPolygon
                poly = max(poly.geoms, key=lambda a: a.area)

            # --- Get Dimensions in METERS ---
            minx, miny, maxx, maxy = poly.bounds
            width_m = maxx - minx
            depth_m = maxy - miny

            # 4. **CRITICAL FILTERING:** Discard structures that are too small or too thin
            # Buildings less than 10 meters on their smallest side are usually noise
            if width_m < 10 or depth_m < 10:
                continue

                # Height estimation (using meters or levels)
            height_m = DEFAULT_HEIGHT
            if 'height' in row and row['height']:
                try:
                    h_str = str(row['height']).lower().replace('m', '').strip()
                    height_m = float(h_str)
                except:
                    pass

            if height_m == DEFAULT_HEIGHT and 'building:levels' in row and row['building:levels']:
                try:
                    levels = float(str(row['building:levels']).strip())
                    height_m = levels * 3.5  # 3.5m per level
                except:
                    pass

            height_m = min(height_m, 60.0)

            # Get Lat/Lng of the centroid for placement
            centroid_proj = poly.centroid
            centroid_geo = gpd.GeoSeries([centroid_proj], crs=gdf_proj.crs).to_crs(gdf.crs).iloc[0]

            name = "Building"
            if 'name' in row and row['name']:
                name = str(row['name'])
            elif 'building' in row and str(row['building']) != 'yes':
                # Use the building type as the name if a formal name is missing
                name = str(row['building']).capitalize()

            # --- Apply Visual Scaling for Frontend ---
            buildings_list.append({
                "name": None,
                "lat": centroid_geo.y,
                "lng": centroid_geo.x,
                "h": height_m / VISUAL_SCALE_FACTOR,
                "w": width_m / VISUAL_SCALE_FACTOR,
                "d": depth_m / VISUAL_SCALE_FACTOR
            })

        print(f"Successfully processed {len(buildings_list)} relevant buildings.")
        buildings_list.extend(MANUAL_BUILDINGS)
        CACHED_BUILDING_DATA = buildings_list
        return buildings_list

    except Exception as e:
        # (KEEP THIS ACCURATE WHS FALLBACK)
        print(f"Error fetching OSM data or processing: {e}")
        print("Returning HARDCODED WHS BUILDING FALLBACK data.")
        VISUAL_SCALE_FACTOR = 3.0

        return [
            # Main Building / Commons
            {"name": "Main Building", "lat": 47.7628, "lng": -122.1578, "h": 15 / VISUAL_SCALE_FACTOR,
             "w": 100 / VISUAL_SCALE_FACTOR, "d": 80 / VISUAL_SCALE_FACTOR},
            # Gym/Athletics
            {"name": "Gymnasium", "lat": 47.7620, "lng": -122.1595, "h": 20 / VISUAL_SCALE_FACTOR,
             "w": 90 / VISUAL_SCALE_FACTOR, "d": 50 / VISUAL_SCALE_FACTOR},
            # CTE/Classroom Block
            {"name": "CTE Wing", "lat": 47.7615, "lng": -122.1575, "h": 12 / VISUAL_SCALE_FACTOR,
             "w": 50 / VISUAL_SCALE_FACTOR, "d": 120 / VISUAL_SCALE_FACTOR},
            # Performing Arts Center
            {"name": "PAC", "lat": 47.7635, "lng": -122.1590, "h": 18 / VISUAL_SCALE_FACTOR,
             "w": 60 / VISUAL_SCALE_FACTOR, "d": 40 / VISUAL_SCALE_FACTOR},
        ]
# --- CORE LOGIC: Fetch Road Network ---
def get_road_network_for_frontend():
    global CACHED_ROAD_DATA
    if CACHED_ROAD_DATA:
        print("Returning cached road data...")
        return CACHED_ROAD_DATA

    try:
        print("Fetching fresh road network data from OSMnx...")
        point = (MAP_CONFIG["CENTER_LAT"], MAP_CONFIG["CENTER_LNG"])
        # Get road network graph within a 800-meter radius
        G = ox.graph_from_point(point, dist=800, network_type="drive")

        # Convert the graph nodes and edges to GeoDataFrames
        nodes, edges = ox.graph_to_gdfs(G)

        roads_list = []
        # We only need the coordinates of the road segments
        for _, row in edges.iterrows():
            if row.geometry:
                # Get the Lat/Lng points of the LineString
                coords = list(row.geometry.coords)
                # Just take the start and end point for simplified visualization
                if len(coords) >= 2:
                    roads_list.append({
                        "start_lat": coords[0][1], "start_lng": coords[0][0],
                        "end_lat": coords[-1][1], "end_lng": coords[-1][0]
                    })

        CACHED_ROAD_DATA = roads_list
        print(f"Successfully processed {len(roads_list)} road segments.")
        return roads_list
    except Exception as e:
        print(f"Error fetching OSM road data: {e}")
        return []
@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    global MOCK_ITEMS_DB
    MOCK_ITEMS_DB = [i for i in MOCK_ITEMS_DB if i["id"] != item_id]
    return {"ok": True}

# --- Endpoints ---

@app.get("/api/mapconfig", response_model=MapConfigResponse)
async def get_map_config():
    """
    FIXED: Calls both building and road data functions and returns all in one object.
    """
    buildings = get_building_data_for_frontend()
    roads = get_road_network_for_frontend()

    return {
        "CENTER_LAT": MAP_CONFIG["CENTER_LAT"],
        "CENTER_LNG": MAP_CONFIG["CENTER_LNG"],
        "MAP_SCALE": MAP_CONFIG["MAP_SCALE"],
        "BUILDINGS": buildings,
        "ROADS": roads
    }


@app.get("/items")
async def get_items():
    return [i for i in MOCK_ITEMS_DB if i['is_approved']]


@app.post("/items/report")
async def report_item(item: ItemCreate):
    new_id = int(time.time())
    new_item = {
        "id": new_id,
        "name": item.name,
        "category": item.category,
        "description": item.description,
        "image_url": "https://via.placeholder.com/300",
        "latitude": item.latitude,
        "longitude": item.longitude,
        "location_label": item.location_label,
        "found_at": datetime.now().isoformat(),
        "is_approved": True,
        "similarity": 0.0
    }
    MOCK_ITEMS_DB.append(new_item)
    return {"status": "success", "message": "Item reported. Waiting for admin approval."}


@app.post("/search")
async def search_items(search: SearchQuery):
    q = search.query.lower()
    return [i for i in MOCK_ITEMS_DB if i['is_approved'] and (q in i['name'].lower() or q in i['category'].lower())]


@app.post("/items/{item_id}/claim")
async def claim_item(item_id: int):
    # Remove item from public view
    for i in MOCK_ITEMS_DB:
        if i['id'] == item_id:
            i['is_approved'] = False
            return {"status": "claimed"}
    raise HTTPException(status_code=404, detail="Item not found")


if __name__ == "__main__":
        uvicorn.run(app, host="0.0.0.0", port=8000)
        app.mount("/", StaticFiles(directory="static", html=True), name="static")
