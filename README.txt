===============================================
EVPath: ROUTE PLANNING APPLICATION FOR EV USERS
================================================


DESCRIPTION
_____________

This project is a user-friendly, open-source EV routing tool designed to generate driving routes based on EV-specific parameters. Unlike generic navigation systems, EVPath considers EV-specific constraints such as battery size, current state-of-charge (SOC), and route optimization preferences.

This folder contains scripts needed to run EVPath locally, specifically:

-`app.py` - Main Flask web app that runs the interface
-`ev_route.py` - Routing logic and pathfinding algorithm
-`build_road_network.py` - Processes and constructs the road network graph sing data from OpenStreetMap, OpenElevation, and OpenChargeMap
-`data/` - Stores all the data required to run EVPath
-`templates/index.html` - Web UI for user input and output
-`static:icons/` - Stores icons used in EVPath
-`requirements.txt` - Contains all the libraries required to run EVPath


INSTALLATION
_____________

1. Make sure you have Python 3.8 or later installed.

2. Download this repository to your local machine.

3. In the terminal, navigate to the project directory:
	cd code

4. (Optional, but highly recommended) Create a virtual environment, by typing the following in the terminal:

	python -m venv evpath 
	source evpath/bin/activate (Mac/Linux)
	evpath\Scripts\activate  (Windows)

5. Install the required packages:

	pip install -r requirements.txt


EXECUTION
___________

1. Make sure the `data/` folder contains the necessary data, specifically:
	
	-evrp_graph.pkl
	-nodes.pkl
	-charging_stations.pkl
	-charging_station_ids.pkl

If not, please sign up for an API Key from OpenChargeMap and update the code in the fetch_charging_stations function. Then, from the project root directory, run the `build_road_network.py` file:
	
	python build_road_network.py

2. From the project root directory, run the main application:
	
	python app.py

3. Open your web browser and navigate to: 

	http://127.0.0.1:5000

4. Use the form on the left hand side of the app to input preferences and EV-parameters:
	
	1) Route Type: Select between “Fastest” for time optimization, “Most Energy Efficient” for energy optimization, or “Hybrid of Energy Efficient and Fastest” for hybrid optimization.

	2) EV Manufacturer, EV Model, Model Year: Select from a list of EV manufacturers to obtain the battery capacity and vehicle efficiency. If model is not available on the list, select “Other” and input battery capacity and vehicle efficiency.

	3) Starting Location and Destination: Enter full address of starting location and destination

	4) Battery Percentage: Use the slider to select the initial state of charge

	5) Click ‘Find Route’: The recommended path will generate in the map, alongside trip summary


For Demo purposes, select:

1) Route Type: “Fastest”
2) EV Manufacturer: “Audi”
3) EV Model: “e-tron GT/RS e-tron GT”
4) Model Year: “2024”
5) Starting Location: 720 Westview Dr SW, Atlanta, GA
6) Destination: 130 Clairemont Ave, Decatur, GA
7) Battery Percentage: Slide to 10%

Other Addresses to Try:

Start: 1345 Piedmont Ave NE, Atlanta, GA 30309
End: 4994 Lawrenceville Hwy, Lilburn, GA 30047

Start: 1 AMB Dr NW, Atlanta, GA 30313
End: 5343 Roberts Dr, Dunwoody, GA 30338

Start: 121 Baker St NW, Atlanta, GA 30313
End: 4651 Britt Rd, Tucker, GA 30084

Start: 2575 Alston Dr SE, Atlanta, GA 30317
End: 95 Mill St, Roswell, GA 30075

Start: 4901 E Jones Bridge Rd, Peachtree Corners, GA 30092
End: 5031 Park Ave, Forest Park, GA 30297


DEMO VIDEO
___________

https://youtu.be/ifZrtxOWxIQ
