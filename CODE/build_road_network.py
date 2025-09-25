import requests

from concurrent.futures import ThreadPoolExecutor
from urllib3.exceptions import InsecureRequestWarning
import urllib3
urllib3.disable_warnings(InsecureRequestWarning)

import networkx as nx
from geopy.distance import geodesic
from geopy.geocoders import Nominatim

import pickle


# Define bounding box for Georgia (min_lat, min_lon, max_lat, max_lon)
bbox = (33.6, -84.5, 34.0, -84.0)

### Step 1: Fetch Road Data from OpenStreetMap ###
def fetch_osm_road_data(bbox):
    """Fetches major road data from OpenStreetMap using Overpass API."""
    overpass_url = "http://overpass-api.de/api/interpreter"
    overpass_query = f"""
        [out:json];
        (
          way["highway"]["highway"!~"residential|service|footway"]({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]});
        );
        out body;
        >;
        out skel qt;
        """

    response = requests.get(overpass_url, params={'data': overpass_query})
    return response.json() if response.status_code == 200 else None

def get_elevation_batch(locations):
    """Fetch elevations for multiple locations at once."""
    url = f"https://api.open-elevation.com/api/v1/lookup?locations=" + "|".join(
        [f"{lat},{lon}" for lat, lon in locations])
    try:
        response = requests.get(url, verify=False)
        response.raise_for_status()
        data = response.json()
        return [res["elevation"] for res in data["results"]]
    except Exception as e:
        print(f"Error fetching elevations: {e}")
        return [None] * len(locations)

def get_oneway(oneway, highway):

    if oneway == "yes":
        return True, False
    elif oneway in ("-1", "reversible"):
        return True, True
    elif oneway == "no":
        return False, False
    elif highway in {
        "motorway", "motorway_link",
        "trunk_link", "primary_link",
        "secondary_link", "tertiary_link"
    }:
        return True, False
    else:
        return False, False

def impute_speed_limit(highway):

    if highway == "motorway":
        return 112.5
    elif highway == "motorway_link":
        return 97.5
    elif highway == "trunk":
        return 90
    elif highway == "trunk_link":
        return 80
    elif highway == "primary":
        return 80
    elif highway == "primary_link":
        return 72.5
    elif highway == "secondary":
        return 62.5
    elif highway == "secondary_link":
        return 57.5
    elif highway == "tertiary":
        return 57.5
    elif highway == "tertiary_link":
        return 47.5
    elif highway == "unclassified":
        return 50
    elif highway == "road":
        return 57.5
    elif highway == "living_street":
        return 22.5
    elif highway == "track":
        return 32.5
    else:
        return 50

def build_road_graph(osm_data):

    G = nx.DiGraph()

    all_nodes = {}
    nodes = {}
    allowed_highways = (
        'motorway', 'motorway_link',
        'trunk', 'trunk_link',
        'primary', 'primary_link',
        'secondary', 'secondary_link',
        'tertiary', 'tertiary_link',
        'unclassified', 'living_street',
        'road',
        'track'
    )

    oneway_highways = ( "motorway", "motorway_link", "trunk_link", "primary_link",
        "secondary_link", "tertiary_link")

    for element in osm_data["elements"]:
        if element["type"] == "node":
            all_nodes[element["id"]] = (element["lat"], element["lon"])

    for element in osm_data["elements"]:
        if element["type"] == "way" and "highway" in element["tags"]:
            if element["tags"].get("highway") in allowed_highways:
                way_nodes = element["nodes"]
                oneway_tag = element["tags"].get("oneway", "unknown").lower()
                highway_tag = element["tags"].get("highway", "unknown").lower()

                for i in range(len(way_nodes) - 1):
                    node1, node2 = way_nodes[i], way_nodes[i + 1]

                    if node1 in all_nodes and node2 in all_nodes:

                        nodes[node1] = all_nodes[node1]
                        nodes[node2] = all_nodes[node2]

                        distance = geodesic(all_nodes[node1], all_nodes[node2]).kilometers

                        max_speed = element["tags"].get("maxspeed", "unknown")
                        min_speed = element["tags"].get("minspeed", "unknown")

                        if max_speed != "unknown":
                            speed = int(max_speed.split(" ")[0]) * 1.60934
                        elif min_speed != "unknown":
                            speed = int(min_speed.split(" ")[0]) * 1.60934
                        else:
                            speed = impute_speed_limit(highway_tag)

                        time = distance/speed

                        if oneway_tag == "yes":
                            G.add_edge(node1, node2, distance=distance, time=time)
                        elif oneway_tag == "-1":
                            G.add_edge(node2, node1, distance=distance, time=time)
                        else:
                            if highway_tag in oneway_highways:
                                G.add_edge(node1, node2, distance=distance, time=time)
                            else:
                                G.add_edge(node1, node2, distance=distance, time=time)
                                G.add_edge(node2, node1, distance=distance, time=time)
    return G, nodes

def add_elevation_to_graph(G, nodes):
    batch_size = 300
    locations = [coords for key, coords in nodes.items()]
    elevation_results = []
    elevations = {}

    with ThreadPoolExecutor(max_workers=batch_size) as executor:
        for i in range(0, len(locations), batch_size):
            batch = locations[i:i+batch_size]
            elevation_results.extend(executor.submit(get_elevation_batch, batch).result())
            print(f"Processed {i+len(batch)}/{len(locations)} rows...")

    for index, node in enumerate(nodes):
        elevations[node] = elevation_results[index]

    for node in G.nodes:
        G.nodes[node]["elevation"] = elevations[node]

    return G, elevations


### Step 3: Fetch & Add Charging Stations ###
def fetch_charging_stations(max_results=2000):
    """Fetches charging station data from OpenChargeMap API."""
    url = "https://api.openchargemap.io/v3/poi/"
    api_key = "INSERT_KEY_HERE" ##fill with API key

    params = {
        "output": "json",
        "countrycode": "US",
        "latitude": 33.7490,
        "longitude": -84.3880,
        "maxresults": max_results,
        "key": api_key
    }
    response = requests.get(url, params=params)
    results = response.json() if response.status_code == 200 else []

    stations = []
    for station in results:
        if "AddressInfo" in station and "Connections" in station:
            lat = station["AddressInfo"].get("Latitude", None)
            long = station["AddressInfo"].get("Longitude", None)

            for connection in station["Connections"]:
                capacity = connection.get("PowerKW", 5)

            stations.append({
                "lat": lat,
                "lon": long,
                "capacity": capacity
            })

    return stations


### Step 4: Assign Nearest Node to Charging Station as a Charging Station ####
def add_charging_stations(G, nodes, charging_stations):
    """Marks nearest graph nodes as charging stations."""
    charging_station_ids = []
    for station in charging_stations:
        nearest_node = min(
            nodes, key=lambda n: (nodes[n][0] - station["lat"]) ** 2 + (nodes[n][1] - station["lon"]) ** 2, default=None
        )
        if nearest_node:
            G.nodes[nearest_node]["charging_station"] = True
            G.nodes[nearest_node]["charging_capacity"] = station["capacity"]
            charging_station_ids.append(nearest_node)

    return G, charging_station_ids


def build_network(save=False):
    road_data = fetch_osm_road_data(bbox)
    print("Road data collected.")
    G, nodes = build_road_graph(road_data)
    print(f"Graph constructed: {len(G.nodes)} nodes, {len(G.edges)} edges.")
    G, elevations = add_elevation_to_graph(G, nodes)
    print(f"Elevations collected: {len(elevations)}")
    print(f"Graph updated with elevations.")
    charging_stations = fetch_charging_stations()
    print(f"Fetched {len(charging_stations)} charging stations.")
    G, charging_station_ids = add_charging_stations(G, nodes, charging_stations)
    print("Charging stations integrated into the graph.")

    if save:
        with open("data/evrp_graph.pkl", "wb") as f:
            pickle.dump(G, f)

        with open("data/nodes.pkl", "wb") as f:
            pickle.dump(nodes, f)

        with open("data/charging_stations.pkl", "wb") as f:
            pickle.dump(charging_stations, f)

        with open("data/charging_station_ids.pkl", "wb") as f:
            pickle.dump(charging_station_ids, f)

        with open("data/elevations.pkl", "wb") as f:
            pickle.dump(elevations, f)

        print("Models successfully saved.")

    return G, nodes, charging_stations, charging_station_ids, elevations

def save_graph(G, filename):
    """Saves the graph as a pickle file."""
    with open(filename, "wb") as f:
        pickle.dump(G, f)
    print("Graph saved.")

def get_coordinates_from_address(address):
    geolocator = Nominatim(user_agent="ev_routing")
    location = geolocator.geocode(address)
    if location:
        return (location.latitude, location.longitude)
    else:
        raise ValueError(f"Could not geocode the address: {address}")


# Call build_network with save=True to save the network
if __name__ == "__main__":
    build_network(save=True)



