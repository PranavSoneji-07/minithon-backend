import json
import networkx as nx

payload = {
  "nodes": [
    { "id": "zone_panvel_north", "type": "source", "demand": -2500 },
    { "id": "zone_panvel_south", "type": "source", "demand": -2000 },
    { "id": "zone_kharghar", "type": "source", "demand": -3000 },
    { "id": "zone_belapur", "type": "source", "demand": -2500 },
    { "id": "zone_vashi", "type": "source", "demand": -3500 },
    { "id": "zone_nerul", "type": "source", "demand": -1500 },
    { "id": "transfer_kalamboli", "type": "transfer", "demand": 0, "capacity": 5000 },
    { "id": "transfer_sanpada", "type": "transfer", "demand": 0, "capacity": 6000 },
    { "id": "transfer_airoli", "type": "transfer", "demand": 0, "capacity": 4000 },
    { "id": "sorting_taloja", "type": "sorting", "demand": 0, "capacity": 3000 },
    { "id": "sorting_mahape", "type": "sorting", "demand": 0, "capacity": 3000 },
    { "id": "landfill_taloja", "type": "sink", "demand": 9000 },
    { "id": "landfill_turbhe", "type": "sink", "demand": 6000 }
  ],
  "links": [
    { "id": "r_panvelN_kalamboli", "source": "zone_panvel_north", "target": "transfer_kalamboli", "capacity": 4000, "distance_km": 5.2, "base_emissions_factor": 1.2 },
    { "id": "r_panvelS_kalamboli", "source": "zone_panvel_south", "target": "transfer_kalamboli", "capacity": 4000, "distance_km": 8.1, "base_emissions_factor": 1.1 },
    { "id": "r_kharghar_kalamboli", "source": "zone_kharghar", "target": "transfer_kalamboli", "capacity": 5000, "distance_km": 6.5, "base_emissions_factor": 1.3 },
    { "id": "r_belapur_sanpada", "source": "zone_belapur", "target": "transfer_sanpada", "capacity": 4500, "distance_km": 4.0, "base_emissions_factor": 1.5 },
    { "id": "r_vashi_sanpada", "source": "zone_vashi", "target": "transfer_sanpada", "capacity": 5000, "distance_km": 3.2, "base_emissions_factor": 1.6 },
    { "id": "r_nerul_sanpada", "source": "zone_nerul", "target": "transfer_sanpada", "capacity": 3000, "distance_km": 5.5, "base_emissions_factor": 1.2 },
    { "id": "r_vashi_airoli", "source": "zone_vashi", "target": "transfer_airoli", "capacity": 4000, "distance_km": 9.8, "base_emissions_factor": 1.1 },
    { "id": "r_kalamboli_taloja", "source": "transfer_kalamboli", "target": "sorting_taloja", "capacity": 6000, "distance_km": 12.0, "base_emissions_factor": 1.0 },
    { "id": "r_sanpada_mahape", "source": "transfer_sanpada", "target": "sorting_mahape", "capacity": 7000, "distance_km": 8.5, "base_emissions_factor": 1.0 },
    { "id": "r_airoli_mahape", "source": "transfer_airoli", "target": "sorting_mahape", "capacity": 5000, "distance_km": 6.0, "base_emissions_factor": 1.0 },
    { "id": "r_taloja_landfill", "source": "sorting_taloja", "target": "landfill_taloja", "capacity": 8000, "distance_km": 4.5, "base_emissions_factor": 0.8 },
    { "id": "r_mahape_landfill", "source": "sorting_mahape", "target": "landfill_turbhe", "capacity": 8000, "distance_km": 5.5, "base_emissions_factor": 0.8 },
    { "id": "bypass_kalamboli_talojaLF", "source": "transfer_kalamboli", "target": "landfill_taloja", "capacity": 9000, "distance_km": 28.5, "base_emissions_factor": 2.5 },
    { "id": "bypass_sanpada_turbheLF", "source": "transfer_sanpada", "target": "landfill_turbhe", "capacity": 9000, "distance_km": 22.0, "base_emissions_factor": 2.8 },
    { "id": "bypass_airoli_turbheLF", "source": "transfer_airoli", "target": "landfill_turbhe", "capacity": 9000, "distance_km": 25.5, "base_emissions_factor": 2.2 },
    { "id": "emergency_vashi_direct", "source": "zone_vashi", "target": "landfill_turbhe", "capacity": 5000, "distance_km": 35.0, "base_emissions_factor": 3.0 }
  ]
}

G = nx.DiGraph()
total_demand = sum(node['demand'] for node in payload['nodes'])
dummy_node = "dummy_overflow"
G.add_node(dummy_node, demand=-total_demand)
PENALTY_WEIGHT = 999999

node_in_map = {}
node_out_map = {}

for node in payload['nodes']:
    capacity = node.get('capacity')
    if capacity is not None and capacity > 0:
        in_node = f"{node['id']}_IN"
        out_node = f"{node['id']}_OUT"
        node_in_map[node['id']] = in_node
        node_out_map[node['id']] = out_node
        G.add_node(in_node, demand=0)
        G.add_node(out_node, demand=node['demand'])
        G.add_edge(in_node, out_node, id=f"fac_limit_{node['id']}", capacity=capacity, weight=0)
    else:
        in_node = node['id']
        out_node = node['id']
        node_in_map[node['id']] = in_node
        node_out_map[node['id']] = out_node
        G.add_node(node['id'], demand=node['demand'])
        
    if node['demand'] < 0:
        G.add_edge(out_node, dummy_node, capacity=-node['demand'], weight=PENALTY_WEIGHT)
    elif node['demand'] > 0:
        G.add_edge(dummy_node, in_node, capacity=node['demand'], weight=PENALTY_WEIGHT)

for edge in payload['links']:
    source = node_out_map.get(edge['source'], edge['source'])
    target = node_in_map.get(edge['target'], edge['target'])
    cost = round(edge['distance_km'] * edge['base_emissions_factor'] * 1000)
    G.add_edge(source, target, capacity=edge['capacity'], weight=cost)

try:
    flow = nx.min_cost_flow(G)
    kalamboli_flow = flow.get('transfer_kalamboli_IN', {}).get('transfer_kalamboli_OUT', 0)
    print(f"Kalamboli Flow: {kalamboli_flow}")
    print("ALL KALAMBOLI OUT EDGES FLOWS:")
    for v, fl in flow.get('transfer_kalamboli_OUT', {}).items():
        if fl > 0:
            print(f" -> {v}: {fl}")
except nx.NetworkXUnfeasible:
    print("Unfeasible!")
