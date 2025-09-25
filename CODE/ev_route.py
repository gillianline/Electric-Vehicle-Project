import numpy as np
import heapq
from geopy.distance import geodesic
from scipy.spatial import KDTree
import folium


class EVRoutePlanner:
    """
    EV Route Planner using the A* Search Algorithm
    """

    def __init__(self, G, nodes, ev_specs, charging_stations):
        self.G = G
        self.nodes = nodes
        self.charging_stations = charging_stations

        self.ev_specs = ev_specs
        self.consumption_rate = 1 / ev_specs["efficiency"] ## EFFICIENCY UNIT IS KM/KWH
        self.ev_capacity = ev_specs["capacity"]


    @staticmethod
    def estimate_speed_from_graph(G, node, k=3):
        speeds = []
        count = 0

        for neighbor in G.neighbors(node):
            edge = G[node][neighbor]

            if "distance" in edge and "time" in edge and edge["time"] > 0:
                speed = edge["distance"] / edge["time"]
                speeds.append(speed)
                count += 1
            if count >= k:
                break

        return np.mean(speeds) if speeds else 50

    @staticmethod
    def estimate_elevation_from_graph(G, node, k=3):
        elevations = []
        count = 0
        current_elevation = G.nodes[node]["elevation"]

        for neighbor in G.neighbors(node):
            edge_elevation = G.nodes[neighbor]["elevation"]
            delta_elevation = edge_elevation - current_elevation
            elevations.append(delta_elevation)
            count += 1

            if count >= k:
                break

        return np.mean(elevations) if elevations else 0

    @staticmethod
    def get_speed_energy_factor(speed):
        if speed < 20:  # very low speed
            return 1.2  # stop-and-go inefficiency
        elif speed < 40:
            return 1.0  # optimal urban speed
        elif speed < 80:
            return 0.9  # efficient cruising
        elif speed < 120:
            return 1.1  # high-speed drag
        else:
            return 1.3  # very inefficient at high speeds

    @staticmethod
    def get_penalty_factor(delta_elevation):
        return delta_elevation * 0.005 if delta_elevation > 0 else 0

    def heuristic(self, current, goal, alpha=1):

        distance = geodesic(self.nodes[current], self.nodes[goal]).kilometers
        speed = self.estimate_speed_from_graph(self.G, current)
        time_cost = distance/speed

        delta_elevation = self.estimate_elevation_from_graph(self.G, current)
        #elevation_penalty = self.get_penalty_factor(delta_elevation)
        consumption_factor = self.get_speed_energy_factor(speed)
        consumption_rate = self.consumption_rate * consumption_factor
        energy_cost = abs(distance) * consumption_rate

        return alpha * time_cost + (1 - alpha) * energy_cost

    def find_nearest_charging_station(self, current):
        road_coords = self.nodes[current]
        charging_station_coords = [self.nodes[id] for id in self.charging_stations]

        tree = KDTree(charging_station_coords)
        idx = tree.query(road_coords)[1]
        nearest_station = self.charging_stations[idx]

        distance_to_station = geodesic(self.nodes[nearest_station], road_coords).kilometers

        return nearest_station, distance_to_station

    def charge_to_max(self, start, goal, initial_soc, alpha):
        print("Navigating to nearest charging station to recharge...")

        battery = initial_soc  * self.ev_capacity

        pq = [(0, start, battery, [])]
        g_score = {node: float("inf") for node in self.nodes}
        g_score[start] = 0

        while pq:
            cost, current_node, battery, path_so_far = heapq.heappop(pq)
            path_so_far = path_so_far + [current_node]

            if current_node == goal:

                print(f"Arrived at charging station {goal}. Recharging to full...")

                return path_so_far

            for neighbor in self.G.neighbors(current_node):
                edge = self.G[current_node][neighbor]
                travel_time = edge["time"]
                distance = edge["distance"]
                speed = distance / travel_time

                delta_elevation = self.G.nodes[neighbor]["elevation"] - self.G.nodes[current_node]["elevation"]
                elevation_penalty = self.get_penalty_factor(delta_elevation)
                energy_cost = abs(distance) * self.consumption_rate * self.get_speed_energy_factor(speed)
                new_battery = battery - energy_cost

                if new_battery < 0:
                    continue

                tentative_g_score = g_score[current_node] + ((alpha * travel_time) + ((1 - alpha) * energy_cost))

                if tentative_g_score < g_score[neighbor]:
                    g_score[neighbor] = tentative_g_score
                    f_score = tentative_g_score + self.heuristic(neighbor, goal, alpha)
                    heapq.heappush(pq, (f_score, neighbor, new_battery, path_so_far))

        print("Failed to reach charging station.")
        return []

    def a_star_search(self, start, goal, initial_soc, user_comfort, alpha):

        battery = initial_soc * self.ev_capacity
        pq = []
        heapq.heappush(pq, (0, start, battery, []))

        g_score = {node: float("inf") for node in self.nodes.keys()}
        g_score[start] = 0

        charging_station_ids = []
        path_so_far = []

        while pq:

            cost, current_node, current_battery, path_so_far = heapq.heappop(pq)

            if current_node == goal:
                path_so_far.append(current_node)
                return path_so_far, charging_station_ids

            current_soc = current_battery / self.ev_capacity
            nearest_station, distance_to_station = self.find_nearest_charging_station(current_node)
            energy_to_station = distance_to_station * self.consumption_rate
            battery_to_station = current_battery - energy_to_station

            if (current_soc < user_comfort) and (battery_to_station > 0):
                if nearest_station:
                    charging_station_ids.append(nearest_station)
                    charge_path = self.charge_to_max(current_node, nearest_station, initial_soc, alpha)

                    #### CASE HERE IF IT FAILS

                    sub_path, sub_charging_ids = self.a_star_search(
                        nearest_station, goal, 1, user_comfort, alpha
                    )

                    charging_station_ids.extend(sub_charging_ids)

                    return path_so_far + charge_path + sub_path, charging_station_ids

            for neighbor in self.G.neighbors(current_node):
                edge = self.G[current_node][neighbor]

                travel_time = edge["time"]
                distance = edge["distance"]
                speed = distance / travel_time

                delta_elevation = self.G.nodes[neighbor]["elevation"] - self.G.nodes[current_node]["elevation"]
                elevation_penalty = self.get_penalty_factor(delta_elevation)
                energy_cost = abs(distance) * self.consumption_rate * self.get_speed_energy_factor(speed)
                new_battery = current_battery - energy_cost

                if new_battery < 0:
                    continue

                tentative_g_score = g_score[current_node] + ((alpha * travel_time) + ((1 - alpha) * energy_cost))

                if tentative_g_score < g_score[neighbor]:
                    g_score[neighbor] = tentative_g_score
                    f_score = tentative_g_score + self.heuristic(neighbor, goal, alpha)
                    heapq.heappush(pq, (f_score, neighbor, new_battery, path_so_far + [current_node]))

        print("Pathfinding complete. Path not found.")

        return path_so_far, charging_station_ids


    def summarize_route(self, path, charging_stops):

        total_distance_km = 0
        total_time_hr = 0
        total_energy = 0

        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]

            if u == v:
                continue
            try:
                edge_data = self.G.get_edge_data(u, v)
                distance_km = edge_data.get("distance", 0)
                time_hr = edge_data.get("time", 0)

                speed = distance_km / time_hr
                consumption_factor = self.get_speed_energy_factor(speed)
                delta_elevation = self.G.nodes[v]["elevation"] - self.G.nodes[u]["elevation"]
                elevation_penalty = self.get_penalty_factor(delta_elevation)
                total_distance_km += distance_km
                total_time_hr += time_hr
                total_energy += distance_km * self.consumption_rate * consumption_factor
            except:
                pass


        total_distance_miles = total_distance_km * 0.621371
        total_time_min = total_time_hr * 60

        charging_time_min = (len(charging_stops) * 30)
        total_time_with_charging_min = (total_time_min + charging_time_min)

        summary = {
            "distance_miles": round(total_distance_miles, 2),
            "time_minutes": round(total_time_min, 2),
            "energy_kWh": round(total_energy, 2),
            "charging_stops": len(charging_stops),
            "total_time_incl_charging_minutes": round(total_time_with_charging_min, 2)
        }

        return summary

    def visualize_path(self, path, charging_station_ids):

        bbox = (33.6, -84.5, 34.0, -84.0)

        start = path[0]
        end = path[-1]

        start_coord = self.nodes[start]
        end_coord = self.nodes[end]

        m = folium.Map(location=start_coord, zoom_start=13)

        folium.Marker(start_coord, popup="Starting Point",
                      icon=folium.Icon(color="green", icon="flag", prefix="fa")).add_to(m)
        folium.Marker(end_coord, popup="Destination Point",
                      icon=folium.Icon(color="red", icon="flag-checkered", prefix="fa")).add_to(m)

        coordinates = [self.nodes[node] for node in path]
        folium.PolyLine(locations=coordinates, color='blue', weight=5, opacity=0.7).add_to(m)

        for station_id in charging_station_ids:
            folium.Marker(self.nodes[station_id],
                          popup="Charging Station",
                          icon=folium.Icon(color='green', icon='bolt')).add_to(m)

        bounds = [(bbox[0], bbox[1]), (bbox[2], bbox[3])]
        folium.Rectangle(
            bounds=bounds,
            color="purple",
            fill=True,
            fill_opacity=0.1,
            weight=2,
            dash_array="5, 5"
        ).add_to(m)

        m.save("ev_route_map.html")
        print("Route map with comparison saved.")













