import pickle
import pandas as pd
from collections import defaultdict
from flask import Flask, request, jsonify, render_template
from ev_route import EVRoutePlanner
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from scipy.spatial import KDTree

app = Flask(__name__)

# Load the graph and data
with open("data/evrp_graph.pkl", "rb") as f:
    G = pickle.load(f)

with open("data/nodes.pkl", "rb") as f:
    nodes = pickle.load(f)

with open("data/charging_station_ids.pkl", "rb") as f:
    charging_station_ids = pickle.load(f)  # Assuming this is a dictionary with charging station data

with open("data/elevations.pkl", "rb") as f:
    elevations = pickle.load(f)

# EV Specs Data to use in algorithm calculations
all_ev = [{"Manufacturer":"Audi","Model":"Q5 Plug-In Hybrid quattro","Model Year":2025,"Electric-Only Range":37.01482,"Battery Capacity":18.0,"Efficiency":2.0563788889},{"Manufacturer":"Audi","Model":"e-tron GT/RS e-tron GT","Model Year":2024,"Electric-Only Range":400.72566,"Battery Capacity":93.0,"Efficiency":4.3088780645},{"Manufacturer":"Audi","Model":"Q4 40 e-tron","Model Year":2024,"Electric-Only Range":426.4751,"Battery Capacity":82.0,"Efficiency":5.2009158537},{"Manufacturer":"Audi","Model":"Q4 45 e-tron","Model Year":2025,"Electric-Only Range":463.48992,"Battery Capacity":81.6,"Efficiency":5.6800235294},{"Manufacturer":"Audi","Model":"Q4 55 e-tron quattro","Model Year":2024,"Electric-Only Range":415.20972,"Battery Capacity":82.4,"Efficiency":5.0389529126},{"Manufacturer":"Audi","Model":"Q4 55 e-tron quattro","Model Year":2025,"Electric-Only Range":415.20972,"Battery Capacity":81.6,"Efficiency":5.0883544118},{"Manufacturer":"Audi","Model":"Q4 e-tron","Model Year":2023,"Electric-Only Range":426.4751,"Battery Capacity":82.0,"Efficiency":5.2009158537},{"Manufacturer":"Audi","Model":"Q4 e-tron quattro","Model Year":2023,"Electric-Only Range":379.80424,"Battery Capacity":95.0,"Efficiency":3.9979393684},{"Manufacturer":"Audi","Model":"Q4 e-tron Sportback","Model Year":2023,"Electric-Only Range":389.46028,"Battery Capacity":82.0,"Efficiency":4.7495156098},{"Manufacturer":"Audi","Model":"Q8 e-tron quattro","Model Year":2024,"Electric-Only Range":458.6619,"Battery Capacity":114.0,"Efficiency":4.02335},{"Manufacturer":"BMW","Model":"XM","Model Year":2025,"Electric-Only Range":49.88954,"Battery Capacity":29.5,"Efficiency":1.6911708475},{"Manufacturer":"Audi","Model":"Q8 Sportback e-tron quattro","Model Year":2024,"Electric-Only Range":476.36464,"Battery Capacity":114.0,"Efficiency":4.178637193},{"Manufacturer":"Audi","Model":"Q8 Sportback e-tron ultra quattro","Model Year":2024,"Electric-Only Range":482.802,"Battery Capacity":114.0,"Efficiency":4.2351052632},{"Manufacturer":"Ford","Model":"Escape FWD PHEV","Model Year":2025,"Electric-Only Range":59.54558,"Battery Capacity":14.5,"Efficiency":4.1065917241},{"Manufacturer":"BMW","Model":"iX M60","Model Year":2024,"Electric-Only Range":476.36464,"Battery Capacity":111.0,"Efficiency":4.2915733333},{"Manufacturer":"BMW","Model":"iX xDrive40","Model Year":2024,"Electric-Only Range":349.22678,"Battery Capacity":111.0,"Efficiency":3.1461872072},{"Manufacturer":"BMW","Model":"iX xDrive50","Model Year":2024,"Electric-Only Range":494.06738,"Battery Capacity":111.0,"Efficiency":4.4510574775},{"Manufacturer":"Kia","Model":"Niro Plug-in Hybrid","Model Year":2025,"Electric-Only Range":53.10822,"Battery Capacity":11.1,"Efficiency":4.7845243243},{"Manufacturer":"Kia","Model":"Sportage Plug-in Hybrid","Model Year":2025,"Electric-Only Range":54.71756,"Battery Capacity":14.0,"Efficiency":3.9083971429},{"Manufacturer":"Chevrolet","Model":"Blazer EV AWD","Model Year":2024,"Electric-Only Range":449.00586,"Battery Capacity":99.0,"Efficiency":4.5354127273},{"Manufacturer":"Chevrolet","Model":"Blazer EV AWD","Model Year":2025,"Electric-Only Range":455.44322,"Battery Capacity":97.4,"Efficiency":4.6760084189},{"Manufacturer":"Chevrolet","Model":"Blazer EV RWD","Model Year":2024,"Electric-Only Range":521.42616,"Battery Capacity":119.2,"Efficiency":4.3743805369},{"Manufacturer":"Chevrolet","Model":"Blazer EV RWD","Model Year":2025,"Electric-Only Range":537.51956,"Battery Capacity":116.0,"Efficiency":4.6337893103},{"Manufacturer":"Chevrolet","Model":"Bolt EUV","Model Year":2023,"Electric-Only Range":397.50698,"Battery Capacity":75.0,"Efficiency":5.3000930667},{"Manufacturer":"Chevrolet","Model":"Bolt EV","Model Year":2023,"Electric-Only Range":416.81906,"Battery Capacity":75.0,"Efficiency":5.5575874667},{"Manufacturer":"Mercedes-Benz","Model":"GLC 350 e 4MATIC with EQ Hybrid Technology","Model Year":2025,"Electric-Only Range":86.90436,"Battery Capacity":31.2,"Efficiency":2.7853961538},{"Manufacturer":"Mercedes-Benz","Model":"GLE 450 e 4MATIC","Model Year":2025,"Electric-Only Range":80.467,"Battery Capacity":31.2,"Efficiency":2.5790705128},{"Manufacturer":"Chevrolet","Model":"Equinox EV AWD","Model Year":2025,"Electric-Only Range":494.06738,"Battery Capacity":97.4,"Efficiency":5.0725603696},{"Manufacturer":"Chevrolet","Model":"Equinox EV FWD","Model Year":2025,"Electric-Only Range":513.37946,"Battery Capacity":97.4,"Efficiency":5.270836345},{"Manufacturer":"Chevrolet","Model":"Equinox EV AWD","Model Year":2024,"Electric-Only Range":458.6619,"Battery Capacity":99.8,"Efficiency":4.5958106212},{"Manufacturer":"Ford","Model":"F150 Lightning 4WD","Model Year":2023,"Electric-Only Range":386.2416,"Battery Capacity":123.0,"Efficiency":3.1401756098},{"Manufacturer":"Chevrolet","Model":"Equinox EV FWD","Model Year":2024,"Electric-Only Range":513.37946,"Battery Capacity":99.8,"Efficiency":5.1440827655},{"Manufacturer":"Ford","Model":"F150 Lightning 4WD","Model Year":2024,"Electric-Only Range":386.2416,"Battery Capacity":124.0,"Efficiency":3.1148516129},{"Manufacturer":"Ford","Model":"F150 Lightning 4WD SR","Model Year":2025,"Electric-Only Range":386.2416,"Battery Capacity":124.0,"Efficiency":3.1148516129},{"Manufacturer":"Ford","Model":"Mustang Mach-E AWD","Model Year":2023,"Electric-Only Range":360.49216,"Battery Capacity":116.0,"Efficiency":3.1076910345},{"Manufacturer":"Ford","Model":"Mustang Mach-E AWD","Model Year":2024,"Electric-Only Range":370.1482,"Battery Capacity":91.4,"Efficiency":4.049761488},{"Manufacturer":"Ford","Model":"Mustang Mach-E AWD Extended","Model Year":2024,"Electric-Only Range":482.802,"Battery Capacity":116.4,"Efficiency":4.1477835052},{"Manufacturer":"Chevrolet","Model":"Silverado EV","Model Year":2024,"Electric-Only Range":632.47062,"Battery Capacity":168.0,"Efficiency":3.7647060714},{"Manufacturer":"Chevrolet","Model":"Silverado EV","Model Year":2024,"Electric-Only Range":724.203,"Battery Capacity":208.0,"Efficiency":3.4817451923},{"Manufacturer":"Ford","Model":"Mustang Mach-E RWD Extended","Model Year":2023,"Electric-Only Range":498.8954,"Battery Capacity":116.0,"Efficiency":4.3008224138},{"Manufacturer":"BMW","Model":"330e Sedan","Model Year":2024,"Electric-Only Range":35.40548,"Battery Capacity":12.0,"Efficiency":2.9504566667},{"Manufacturer":"BMW","Model":"330e xDrive","Model Year":2024,"Electric-Only Range":32.1868,"Battery Capacity":12.0,"Efficiency":2.6822333333},{"Manufacturer":"Hyundai","Model":"Ioniq 5 Long range AWD","Model Year":2024,"Electric-Only Range":418.4284,"Battery Capacity":77.0,"Efficiency":5.4341350649},{"Manufacturer":"Hyundai","Model":"Ioniq 5 Long range RWD","Model Year":2024,"Electric-Only Range":487.63002,"Battery Capacity":77.0,"Efficiency":6.3328574026},{"Manufacturer":"Hyundai","Model":"Ioniq 5 N","Model Year":2025,"Electric-Only Range":355.66414,"Battery Capacity":84.1,"Efficiency":4.2290623068},{"Manufacturer":"Hyundai","Model":"Ioniq 5 RWD","Model Year":2025,"Electric-Only Range":511.77012,"Battery Capacity":84.1,"Efficiency":6.0852570749},{"Manufacturer":"Hyundai","Model":"Ioniq 5 Standard Range","Model Year":2025,"Electric-Only Range":394.2883,"Battery Capacity":63.1,"Efficiency":6.2486259905},{"Manufacturer":"Hyundai","Model":"Ioniq 5 Standard range RWD","Model Year":2024,"Electric-Only Range":354.0548,"Battery Capacity":58.0,"Efficiency":6.1043931034},{"Manufacturer":"BMW","Model":"XM","Model Year":2024,"Electric-Only Range":49.88954,"Battery Capacity":29.0,"Efficiency":1.7203289655},{"Manufacturer":"Hyundai","Model":"Ioniq 6 Standard Range","Model Year":2025,"Electric-Only Range":386.2416,"Battery Capacity":53.3,"Efficiency":7.2465590994},{"Manufacturer":"Hyundai","Model":"Kona Electric","Model Year":2023,"Electric-Only Range":415.20972,"Battery Capacity":64.0,"Efficiency":6.487651875},{"Manufacturer":"Hyundai","Model":"Kona Electric Standard Range","Model Year":2025,"Electric-Only Range":321.868,"Battery Capacity":48.5,"Efficiency":6.6364536082},{"Manufacturer":"Kia","Model":"EV6 AWD GT","Model Year":2023,"Electric-Only Range":331.52404,"Battery Capacity":77.0,"Efficiency":4.305507013},{"Manufacturer":"Kia","Model":"EV6 AWD GT","Model Year":2024,"Electric-Only Range":350.83612,"Battery Capacity":77.0,"Efficiency":4.5563132468},{"Manufacturer":"Kia","Model":"EV6 Long Range RWD","Model Year":2024,"Electric-Only Range":498.8954,"Battery Capacity":77.0,"Efficiency":6.479161039},{"Manufacturer":"Kia","Model":"EV6 Standard Range RWD","Model Year":2024,"Electric-Only Range":373.36688,"Battery Capacity":77.0,"Efficiency":4.8489205195},{"Manufacturer":"Hyundai","Model":"Ioniq 6 Standard range RWD","Model Year":2023,"Electric-Only Range":386.2416,"Battery Capacity":53.0,"Efficiency":7.2875773585},{"Manufacturer":"Hyundai","Model":"Ioniq 6 Standard range RWD","Model Year":2024,"Electric-Only Range":386.2416,"Battery Capacity":53.0,"Efficiency":7.2875773585},{"Manufacturer":"Kia","Model":"EV9 Long Range RWD","Model Year":2025,"Electric-Only Range":489.23936,"Battery Capacity":99.9,"Efficiency":4.8972908909},{"Manufacturer":"Kia","Model":"EV9 Standard Range RWD","Model Year":2025,"Electric-Only Range":370.1482,"Battery Capacity":76.2,"Efficiency":4.8575879265},{"Manufacturer":"Kia","Model":"Niro Electric","Model Year":2023,"Electric-Only Range":407.16302,"Battery Capacity":64.0,"Efficiency":6.3619221875},{"Manufacturer":"Kia","Model":"Niro Electric","Model Year":2024,"Electric-Only Range":407.16302,"Battery Capacity":64.0,"Efficiency":6.3619221875},{"Manufacturer":"Kia","Model":"Niro Electric","Model Year":2025,"Electric-Only Range":407.16302,"Battery Capacity":64.8,"Efficiency":6.2833799383},{"Manufacturer":"Hyundai","Model":"Tucson Plug-in Hybrid","Model Year":2024,"Electric-Only Range":53.10822,"Battery Capacity":13.0,"Efficiency":4.0852476923},{"Manufacturer":"Kia","Model":"EV9 Long Range RWD","Model Year":2024,"Electric-Only Range":489.23936,"Battery Capacity":99.0,"Efficiency":4.9418117172},{"Manufacturer":"Kia","Model":"Sorento Plug-in Hybrid","Model Year":2024,"Electric-Only Range":51.49888,"Battery Capacity":13.0,"Efficiency":3.9614523077},{"Manufacturer":"Kia","Model":"Sportage Plug-in Hybrid","Model Year":2024,"Electric-Only Range":54.71756,"Battery Capacity":13.0,"Efficiency":4.2090430769},{"Manufacturer":"Kia","Model":"EV9 Standard Range RWD","Model Year":2024,"Electric-Only Range":370.1482,"Battery Capacity":76.0,"Efficiency":4.8703710526},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+","Model Year":2024,"Electric-Only Range":370.1482,"Battery Capacity":95.0,"Efficiency":3.8962968421},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+","Model Year":2024,"Electric-Only Range":370.1482,"Battery Capacity":95.8,"Efficiency":3.8637599165},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+","Model Year":2025,"Electric-Only Range":354.0548,"Battery Capacity":95.8,"Efficiency":3.6957703549},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+ (SUV)","Model Year":2024,"Electric-Only Range":378.1949,"Battery Capacity":95.0,"Efficiency":3.9809989474},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+ (SUV)","Model Year":2024,"Electric-Only Range":378.1949,"Battery Capacity":95.8,"Efficiency":3.9477546973},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQE 4MATIC+ (SUV)","Model Year":2025,"Electric-Only Range":370.1482,"Battery Capacity":95.8,"Efficiency":3.8637599165},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQS 4MATIC+","Model Year":2022,"Electric-Only Range":445.78718,"Battery Capacity":111.0,"Efficiency":4.0161007207},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQS 4MATIC+","Model Year":2024,"Electric-Only Range":490.8487,"Battery Capacity":111.0,"Efficiency":4.4220603604},{"Manufacturer":"Mercedes-Benz","Model":"AMG EQS 4MATIC+","Model Year":2025,"Electric-Only Range":506.9421,"Battery Capacity":122.0,"Efficiency":4.1552631148},{"Manufacturer":"Mercedes-Benz","Model":"EQB 250+","Model Year":2024,"Electric-Only Range":403.94434,"Battery Capacity":72.2,"Efficiency":5.5947969529},{"Manufacturer":"Mercedes-Benz","Model":"EQB 300 4MATIC","Model Year":2024,"Electric-Only Range":329.9147,"Battery Capacity":72.2,"Efficiency":4.5694556787},{"Manufacturer":"Mercedes-Benz","Model":"EQB 350 4MATIC","Model Year":2024,"Electric-Only Range":333.13338,"Battery Capacity":72.2,"Efficiency":4.6140357341},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350 4MATIC","Model Year":2024,"Electric-Only Range":450.6152,"Battery Capacity":95.0,"Efficiency":4.7433178947},{"Manufacturer":"Mercedes-Benz","Model":"EQB 300 4MATIC","Model Year":2022,"Electric-Only Range":391.06962,"Battery Capacity":73.0,"Efficiency":5.3571180822},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350 4MATIC","Model Year":2025,"Electric-Only Range":429.69378,"Battery Capacity":95.8,"Efficiency":4.4853212944},{"Manufacturer":"Mercedes-Benz","Model":"EQB 350 4MATIC","Model Year":2022,"Electric-Only Range":365.32018,"Battery Capacity":73.0,"Efficiency":5.0043860274},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350 4MATIC (SUV)","Model Year":2024,"Electric-Only Range":426.4751,"Battery Capacity":88.9,"Efficiency":4.7972452193},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350 4MATIC (SUV)","Model Year":2025,"Electric-Only Range":407.16302,"Battery Capacity":95.8,"Efficiency":4.2501359081},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350+","Model Year":2024,"Electric-Only Range":479.58332,"Battery Capacity":95.0,"Efficiency":5.0482454737},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350+","Model Year":2025,"Electric-Only Range":495.67672,"Battery Capacity":95.7,"Efficiency":5.1794850575},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350+ (SUV)","Model Year":2024,"Electric-Only Range":494.06738,"Battery Capacity":101.6,"Efficiency":4.8628679134},{"Manufacturer":"Mercedes-Benz","Model":"EQE 350+ (SUV)","Model Year":2025,"Electric-Only Range":486.02068,"Battery Capacity":101.6,"Efficiency":4.7836681102},{"Manufacturer":"Mercedes-Benz","Model":"EQE 500 4MATIC","Model Year":2024,"Electric-Only Range":479.58332,"Battery Capacity":88.0,"Efficiency":5.4498104545},{"Manufacturer":"Mercedes-Benz","Model":"EQE 500 4MATIC","Model Year":2025,"Electric-Only Range":428.08444,"Battery Capacity":95.8,"Efficiency":4.4685223382},{"Manufacturer":"Mercedes-Benz","Model":"EQE 500 4MATIC (SUV)","Model Year":2024,"Electric-Only Range":453.83388,"Battery Capacity":95.7,"Efficiency":4.7422557994},{"Manufacturer":"Mercedes-Benz","Model":"EQE 500 4MATIC (SUV)","Model Year":2025,"Electric-Only Range":424.86576,"Battery Capacity":95.8,"Efficiency":4.4349244259},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450 4MATIC","Model Year":2023,"Electric-Only Range":547.1756,"Battery Capacity":111.0,"Efficiency":4.9295099099},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450 4MATIC","Model Year":2024,"Electric-Only Range":555.2223,"Battery Capacity":107.0,"Efficiency":5.1889934579},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450 4MATIC","Model Year":2025,"Electric-Only Range":590.62778,"Battery Capacity":122.0,"Efficiency":4.8412113115},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450 4MATIC (SUV)","Model Year":2023,"Electric-Only Range":458.6619,"Battery Capacity":111.0,"Efficiency":4.1320891892},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450/580 4MATIC (SUV)","Model Year":2024,"Electric-Only Range":531.0822,"Battery Capacity":122.0,"Efficiency":4.3531327869},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450+","Model Year":2024,"Electric-Only Range":566.48768,"Battery Capacity":111.0,"Efficiency":5.1034926126},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450+","Model Year":2025,"Electric-Only Range":519.81682,"Battery Capacity":122.0,"Efficiency":4.2607936066},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450+ (SUV)","Model Year":2023,"Electric-Only Range":490.8487,"Battery Capacity":111.0,"Efficiency":4.4220603604},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450+ (SUV)","Model Year":2024,"Electric-Only Range":545.56626,"Battery Capacity":122.0,"Efficiency":4.4718545902},{"Manufacturer":"Mercedes-Benz","Model":"EQS 450+ (SUV)","Model Year":2025,"Electric-Only Range":519.81682,"Battery Capacity":122.0,"Efficiency":4.2607936066},{"Manufacturer":"Mercedes-Benz","Model":"EQS 580 4MATIC","Model Year":2024,"Electric-Only Range":555.2223,"Battery Capacity":107.0,"Efficiency":5.1889934579},{"Manufacturer":"Mercedes-Benz","Model":"EQS 580 4MATIC","Model Year":2025,"Electric-Only Range":597.06514,"Battery Capacity":122.0,"Efficiency":4.8939765574},{"Manufacturer":"Mercedes-Benz","Model":"EQS 580 4MATIC (SUV)","Model Year":2023,"Electric-Only Range":458.6619,"Battery Capacity":111.0,"Efficiency":4.1320891892},{"Manufacturer":"Mercedes-Benz","Model":"EQS 680 4MATIC Maybach (SUV)","Model Year":2024,"Electric-Only Range":450.6152,"Battery Capacity":111.0,"Efficiency":4.0595963964},{"Manufacturer":"Mercedes-Benz","Model":"EQS 680 4MATIC Maybach (SUV)","Model Year":2024,"Electric-Only Range":516.59814,"Battery Capacity":122.0,"Efficiency":4.2344109836},{"Manufacturer":"Mercedes-Benz","Model":"EQS 680 4MATIC Maybach (SUV)","Model Year":2025,"Electric-Only Range":486.02068,"Battery Capacity":122.0,"Efficiency":3.9837760656},{"Manufacturer":"Nissan","Model":"ARIYA e-4ORCE 63kWh","Model Year":2025,"Electric-Only Range":329.9147,"Battery Capacity":65.8,"Efficiency":5.0139012158},{"Manufacturer":"Nissan","Model":"ARIYA ENG+/EVO+/PLAT+ e-4ORCE 87kWh","Model Year":2023,"Electric-Only Range":413.60038,"Battery Capacity":90.0,"Efficiency":4.5955597778},{"Manufacturer":"Nissan","Model":"ARIYA ENGAGE e-4ORCE 63kWh","Model Year":2023,"Electric-Only Range":329.9147,"Battery Capacity":65.0,"Efficiency":5.0756107692},{"Manufacturer":"Nissan","Model":"ARIYA ENGAGE e-4ORCE 63kWh","Model Year":2024,"Electric-Only Range":329.9147,"Battery Capacity":65.8,"Efficiency":5.0139012158},{"Manufacturer":"Nissan","Model":"ARIYA ENGAGE FWD 63kWh","Model Year":2024,"Electric-Only Range":347.61744,"Battery Capacity":65.8,"Efficiency":5.2829398176},{"Manufacturer":"Nissan","Model":"ARIYA ENGAGE+/EVOLVE+ e-4ORCE 87kWh","Model Year":2024,"Electric-Only Range":437.74048,"Battery Capacity":90.8,"Efficiency":4.8209303965},{"Manufacturer":"Nissan","Model":"ARIYA EVOLVE+ FWD 87kWh","Model Year":2025,"Electric-Only Range":465.09926,"Battery Capacity":90.8,"Efficiency":5.1222385463},{"Manufacturer":"Nissan","Model":"ARIYA FWD 63kWh","Model Year":2025,"Electric-Only Range":347.61744,"Battery Capacity":65.8,"Efficiency":5.2829398176},{"Manufacturer":"Nissan","Model":"LEAF","Model Year":2023,"Electric-Only Range":239.79166,"Battery Capacity":40.0,"Efficiency":5.9947915},{"Manufacturer":"Nissan","Model":"LEAF","Model Year":2024,"Electric-Only Range":239.79166,"Battery Capacity":40.0,"Efficiency":5.9947915},{"Manufacturer":"Nissan","Model":"LEAF","Model Year":2025,"Electric-Only Range":239.79166,"Battery Capacity":40.3,"Efficiency":5.9501652605},{"Manufacturer":"Nissan","Model":"LEAF","Model Year":2025,"Electric-Only Range":341.18008,"Battery Capacity":60.6,"Efficiency":5.6300343234},{"Manufacturer":"Mercedes-Benz","Model":"G 580 with EQ Technology","Model Year":2025,"Electric-Only Range":384.63226,"Battery Capacity":122.0,"Efficiency":3.1527234426},{"Manufacturer":"Nissan","Model":"LEAF SV","Model Year":2023,"Electric-Only Range":341.18008,"Battery Capacity":60.0,"Efficiency":5.6863346667},{"Manufacturer":"Nissan","Model":"LEAF SV","Model Year":2024,"Electric-Only Range":341.18008,"Battery Capacity":60.0,"Efficiency":5.6863346667},{"Manufacturer":"Nissan","Model":"ARIYA ENGAGE FWD 63kWh","Model Year":2023,"Electric-Only Range":347.61744,"Battery Capacity":65.0,"Efficiency":5.3479606154},{"Manufacturer":"Audi","Model":"Q5 TFSI e","Model Year":2023,"Electric-Only Range":35.40548,"Battery Capacity":17.0,"Efficiency":2.0826752941},{"Manufacturer":"BMW","Model":"330e Sedan","Model Year":2023,"Electric-Only Range":35.40548,"Battery Capacity":12.0,"Efficiency":2.9504566667},{"Manufacturer":"BMW","Model":"330e xDrive","Model Year":2023,"Electric-Only Range":32.1868,"Battery Capacity":12.0,"Efficiency":2.6822333333},{"Manufacturer":"BMW","Model":"530e Sedan","Model Year":2023,"Electric-Only Range":33.79614,"Battery Capacity":12.0,"Efficiency":2.816345},{"Manufacturer":"BMW","Model":"530e xDrive Sedan","Model Year":2023,"Electric-Only Range":30.57746,"Battery Capacity":12.0,"Efficiency":2.5481216667},{"Manufacturer":"BMW","Model":"X5 xDrive45e","Model Year":2023,"Electric-Only Range":49.88954,"Battery Capacity":24.0,"Efficiency":2.0787308333},{"Manufacturer":"BMW","Model":"XM","Model Year":2023,"Electric-Only Range":49.88954,"Battery Capacity":29.0,"Efficiency":1.7203289655},{"Manufacturer":"Ford","Model":"Escape FWD PHEV","Model Year":2023,"Electric-Only Range":59.54558,"Battery Capacity":14.0,"Efficiency":4.2532557143},{"Manufacturer":"Hyundai","Model":"Santa Fe Plug-in Hybrid","Model Year":2023,"Electric-Only Range":49.88954,"Battery Capacity":13.0,"Efficiency":3.8376569231},{"Manufacturer":"Hyundai","Model":"Tucson Plug-in Hybrid","Model Year":2023,"Electric-Only Range":53.10822,"Battery Capacity":13.0,"Efficiency":4.0852476923},{"Manufacturer":"Kia","Model":"Niro Plug-in Hybrid","Model Year":2023,"Electric-Only Range":54.71756,"Battery Capacity":11.0,"Efficiency":4.9743236364},{"Manufacturer":"Kia","Model":"Sorento Plug-in Hybrid","Model Year":2023,"Electric-Only Range":51.49888,"Battery Capacity":13.0,"Efficiency":3.9614523077},{"Manufacturer":"Kia","Model":"Sportage Plug-in Hybrid","Model Year":2023,"Electric-Only Range":54.71756,"Battery Capacity":14.0,"Efficiency":3.9083971429},{"Manufacturer":"Mercedes-Benz","Model":"S 580 e 4MATIC","Model Year":2023,"Electric-Only Range":90.12304,"Battery Capacity":22.0,"Efficiency":4.0965018182},{"Manufacturer":"Tesla","Model":"Model 3 Long Range AWD-E","Model Year":2024,"Electric-Only Range":548.78494,"Battery Capacity":81.4,"Efficiency":6.7418297297},{"Manufacturer":"Tesla","Model":"Model 3 RWD","Model Year":2023,"Electric-Only Range":437.74048,"Battery Capacity":60.9,"Efficiency":7.1878568144},{"Manufacturer":"Tesla","Model":"Model S ","Model Year":2023,"Electric-Only Range":651.7827,"Battery Capacity":104.0,"Efficiency":6.2671413462},{"Manufacturer":"Tesla","Model":"Model S ","Model Year":2024,"Electric-Only Range":646.95468,"Battery Capacity":104.4,"Efficiency":6.196883908},{"Manufacturer":"Tesla","Model":"Model Y Long Range AWD-I","Model Year":2024,"Electric-Only Range":495.67672,"Battery Capacity":83.4,"Efficiency":5.9433659472},{"Manufacturer":"Volkswagen","Model":"ID.4 AWD Pro/Pro S","Model Year":2023,"Electric-Only Range":410.3817,"Battery Capacity":81.0,"Efficiency":5.0664407407},{"Manufacturer":"Volkswagen","Model":"ID.4 AWD Pro/Pro S","Model Year":2024,"Electric-Only Range":423.25642,"Battery Capacity":81.0,"Efficiency":5.2253879012},{"Manufacturer":"Volkswagen","Model":"ID. Buzz","Model Year":2025,"Electric-Only Range":376.58556,"Battery Capacity":91.7,"Efficiency":4.106712759},{"Manufacturer":"Volkswagen","Model":"ID. Buzz 4Motion","Model Year":2025,"Electric-Only Range":371.75754,"Battery Capacity":91.7,"Efficiency":4.0540625954}]

ev_dict = defaultdict(lambda: defaultdict(dict))

for car in all_ev:
    manufacturer = car["Manufacturer"]
    model = car["Model"]
    year = car["Model Year"]
    ev_dict[manufacturer][model][year] = {
        "Battery Capacity": car["Battery Capacity"],
        "Efficiency": car["Efficiency"]
    }

ev_specs = {mfg: {model: dict(years) for model, years in models.items()} for mfg, models in ev_dict.items()}

# Extract coordinates and corresponding node IDs
node_coords = list(nodes.values())  # [(lat, lon), ...]
node_ids = list(nodes.keys())       # [node_id, ...]

# Build KDTree for fast nearest-neighbor lookup
road_tree = KDTree(node_coords)

# Add elevation data to graph nodes
for node_id, elevation in elevations.items():
    if node_id in G.nodes:
        G.nodes[node_id]["elevation"] = elevation

# Default EV specs
default_ev_specs = {
    "capacity": 60,        # kWh
    "efficiency": 4.0      # miles per kWh
}

# Geocoder setup
geolocator = Nominatim(user_agent="ev_route_planner")

def geocode_address(address):
    try:
        location = geolocator.geocode(address)
        if location:
            return (location.latitude, location.longitude)
    except Exception as e:
        print(f"Geocoding error: {e}")
    return None

def find_nearest_node(lat, lon):
    idx = road_tree.query((lat, lon))[1]
    return node_ids[idx]

def remove_consecutive_duplicates(path):
    if not path:
        return path
    cleaned = [path[0]]
    for node in path[1:]:
        if node != cleaned[-1]:
            cleaned.append(node)
    return cleaned

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/plan_route", methods=["POST"])
def plan_route():
    start = request.form.get("start_location")
    end = request.form.get("end_location")
    route_type = request.form.get("route_type", "fastest")
    manufacturer = request.form.get("manufacturer")
    model = request.form.get("model")
    year = request.form.get("year")

    user_ev_specs = default_ev_specs

    # Check if 'Other' was selected for manufacturer, model, or year
    if manufacturer == "Other" or model == "Other" or year == "Other":

        capacity = request.form.get("battery_capacity")
        efficiency = request.form.get("efficiency")

        user_ev_specs = {"capacity": float(capacity),
                        "efficiency": float(efficiency)}

    # Look up the EV specs in the nested dictionary by manufacturer -> model -> year
    if manufacturer in ev_specs:
        if model in ev_specs[manufacturer]:
            if int(year) in ev_specs[manufacturer][model]:

                user_ev_specs = {
                    "capacity": ev_specs[manufacturer][model][int(year)]["Battery Capacity"],
                    "efficiency": ev_specs[manufacturer][model][int(year)]["Efficiency"],
                }

    print(user_ev_specs)
    user_soc = request.form.get("soc", 1.0)  # SOC from slider, default 100% (fully charged)

    try:
        #user_ev_specs["capacity"] = float(user_ev_specs["capacity"])  # Convert to float for calculation
        user_soc = float(user_soc)  # Convert SOC to a float (0.0 to 1.0 range)
    except ValueError:
        return jsonify({"error": "Invalid input for battery capacity or state of charge."})

    # Check if SOC is within valid range (0 - 1)
    if user_soc < 0 or user_soc > 1:
        return jsonify({"error": "State of charge must be between 0 and 1."})

    # Convert addresses to lat/lon
    start_coords = geocode_address(start)
    end_coords = geocode_address(end)

    if not start_coords or not end_coords:
        return jsonify({"error": "Could not geocode one or both addresses. Please select different start and/or destination addresses."})

    # Find nearest nodes
    start_node = find_nearest_node(*start_coords)
    end_node = find_nearest_node(*end_coords)

    if start_node is None or end_node is None:
        return jsonify({"error": "Could not find route nodes for start/destination locations."})

    # Route preference
    if route_type == "fastest":
        alpha = 1.0
    elif route_type == "hybrid":
        alpha = 0.5
    else:
        alpha = 0.0

    planner = EVRoutePlanner(G, nodes, user_ev_specs, charging_station_ids)

    # Route planning
    try:
        path, charging_ids = planner.a_star_search(
            start_node,
            end_node,
            initial_soc=user_soc,  # Use user input SOC
            user_comfort=0.2,
            alpha=alpha
        )
        
        path = remove_consecutive_duplicates(path)
    except Exception as e:
        return jsonify({"error": f"Route planning failed: {str(e)}"})

    # Calculate route stats
    total_distance = 0
    
    # Initialize the battery state
    remaining_kWh = user_ev_specs["capacity"] * user_soc  # Initial charge in kWh
    for i in range(len(path) - 1):
        s_node = path[i]
        e_node = path[i + 1]

        if not G.has_edge(s_node, e_node):
            print(f"⚠️ Warning: No edge between {s_node} and {e_node}")
            continue

        if s_node not in G.nodes or e_node not in G.nodes:
            print(f"⚠️ Warning: One of the nodes ({s_node}, {e_node}) is not in the graph.")
            continue

        edge_distance = G[s_node][e_node].get('distance', 0)
        s_elev = G.nodes[s_node].get('elevation', 0)
        e_elev = G.nodes[e_node].get('elevation', 0)
        elevation_change = e_elev - s_elev

        # Adjust distance for elevation change
        distance_with_elevation = edge_distance * (1 + 0.05 * elevation_change)  # Adjust by 5% for elevation
        total_distance += distance_with_elevation
        
        # Calculate energy consumed for this segment
        energy_used = distance_with_elevation / user_ev_specs["efficiency"]
        
        # Subtract energy used from remaining battery
        remaining_kWh -= energy_used

        # If this node is a charging station, recharge the battery
        if s_node in charging_ids:
            remaining_kWh = user_ev_specs["capacity"]

    # Calculate the energy consumed based on distance and efficiency
    #energy_consumed = total_distance / user_ev_specs["efficiency"]

    # Calculate remaining energy in the battery
    remaining_kWh = remaining_kWh

    # Ensure remaining energy is non-negative
    remaining_kWh = max(0, remaining_kWh)

    # Calculate the remaining battery percentage
    remaining_percent = (remaining_kWh / user_ev_specs["capacity"]) * 100

    # Build summary
    summary = planner.summarize_route(path, charging_ids)
    summary["battery_remaining_percent"] = round(remaining_percent, 2)

    # Convert path to coordinates
    route_coords = [nodes[node] for node in path]

    # Include charging stations coordinates for front end
    charging_station_coords = [nodes[charging_id] for charging_id in charging_ids]

    return jsonify({
        "route": route_coords,
        "summary": summary,
        "charging_stations": charging_station_coords
    })

if __name__ == "__main__":
    app.run(debug=True)
