import networkx as nx
import heapq
from app.models.schemas import GraphPayload, SimulationResponse, AnnotatedLink, WidestPathResponse

def get_min_cut_bottlenecks(payload: GraphPayload, node_in_map: dict, node_out_map: dict) -> set:
    G_cut = nx.DiGraph()
    super_source = "SUPER_SOURCE"
    super_sink = "SUPER_SINK"
    
    G_cut.add_node(super_source)
    G_cut.add_node(super_sink)
    
    for node in payload.nodes:
        in_n = node_in_map.get(node.id, node.id)
        out_n = node_out_map.get(node.id, node.id)
        
        if node.capacity is not None and node.capacity > 0:
            G_cut.add_edge(in_n, out_n, capacity=node.capacity, id=f"fac_limit_{node.id}")
            
        if node.demand < 0:
            G_cut.add_edge(super_source, out_n, capacity=-node.demand)
        elif node.demand > 0:
            G_cut.add_edge(in_n, super_sink, capacity=node.demand)
            
    for edge in payload.links:
        src = node_out_map.get(edge.source, edge.source)
        tgt = node_in_map.get(edge.target, edge.target)
        G_cut.add_edge(src, tgt, capacity=edge.capacity, id=edge.id)
        
    try:
        _, partition = nx.minimum_cut(G_cut, super_source, super_sink)
        reachable, non_reachable = partition
        bottlenecks = set()
        for u in reachable:
            for v in G_cut[u]:
                if v in non_reachable:
                    edge_data = G_cut.get_edge_data(u, v)
                    if 'id' in edge_data:
                        bottlenecks.add(edge_data['id'])
        return bottlenecks
    except nx.NetworkXError:
        return set()

def run_simulation_logic(payload: GraphPayload) -> SimulationResponse:
    G = nx.DiGraph()
    SUPER_SOURCE = "SUPER_SOURCE"
    SUPER_SINK = "SUPER_SINK"
    
    G.add_node(SUPER_SOURCE)
    G.add_node(SUPER_SINK)
    
    node_in_map = {}
    node_out_map = {}
    
    for node in payload.nodes:
        # Node Split Trick
        if node.capacity is not None and node.capacity > 0:
            in_node = f"{node.id}_IN"
            out_node = f"{node.id}_OUT"
            node_in_map[node.id] = in_node
            node_out_map[node.id] = out_node
            
            G.add_node(in_node, type=node.type)
            G.add_node(out_node, type=node.type)
            
            # Normal facility limit (Strictly enforced)
            G.add_edge(in_node, out_node, id=f"fac_limit_{node.id}", capacity=node.capacity, weight=0, distance_km=0.0, base_emissions_factor=0.0)
        else:
            in_node = node.id
            out_node = node.id
            node_in_map[node.id] = in_node
            node_out_map[node.id] = out_node
            
            G.add_node(node.id, type=node.type)

        # 2. Connect Supplies and Demands to SUPER Nodes
        if node.demand < 0:
            # Source nodes generate supply
            G.add_edge(SUPER_SOURCE, out_node, capacity=-node.demand, weight=0)
            
        elif node.type == "sink":
            # Normal landfill capacity (Strict)
            G.add_edge(out_node, SUPER_SINK, id=f"sink_limit_{node.id}", capacity=node.demand, weight=0)

    for edge in payload.links:
        source = node_out_map.get(edge.source, edge.source)
        target = node_in_map.get(edge.target, edge.target)
        cost = round(edge.distance_km * edge.base_emissions_factor * 1000)
        
        # Use dummy nodes to support multigraph-like duplicate edges safely
        dummy = f"link_{edge.id}"
        G.add_edge(source, dummy, id=edge.id, capacity=edge.capacity, weight=cost, distance_km=edge.distance_km, base_emissions_factor=edge.base_emissions_factor, orig_source=source, orig_target=target)
        G.add_edge(dummy, target, capacity=edge.capacity, weight=0)

    try:
        # max_flow_min_cost prioritizes maximum throughput first, then minimizes cost
        flow_dict = nx.max_flow_min_cost(G, SUPER_SOURCE, SUPER_SINK)
    except nx.NetworkXUnfeasible:
        return SimulationResponse(error="System failure: Unroutable topology.")

    # 3. Min Cut Bottleneck Analysis (still identifies physical choke points accurately)
    true_bottlenecks = get_min_cut_bottlenecks(payload, node_in_map, node_out_map)

    # 4. Merge normal flow and overload flow back into a single edge definition
    edge_results = {}
    
    for u in flow_dict:
        for v, flow_volume in flow_dict[u].items():
            if flow_volume > 0:
                edge_data = G.get_edge_data(u, v)
                if not edge_data:
                    continue
                    
                edge_id = edge_data.get('id', '')
                
                # Filter out internal mathematical abstractions before returning to React
                if not edge_id or edge_id.startswith('sink_limit_') or u == SUPER_SOURCE or v == SUPER_SINK:
                    continue
                
                if edge_id not in edge_results:
                    edge_results[edge_id] = {
                        "id": edge_id,
                        "source": edge_data.get('orig_source', u),
                        "target": edge_data.get('orig_target', v),
                        "flow_volume": 0,
                        "is_bottleneck": edge_id in true_bottlenecks,
                        "emissions": 0.0,
                        "_dist": edge_data.get('distance_km', 0.0),
                        "_factor": edge_data.get('base_emissions_factor', 0.0)
                    }
                
                edge_results[edge_id]["flow_volume"] += flow_volume
                edge_results[edge_id]["emissions"] += flow_volume * edge_results[edge_id]["_dist"] * edge_results[edge_id]["_factor"]

    annotated_links = []
    for data in edge_results.values():
        annotated_links.append(AnnotatedLink(
            id=data["id"],
            source=data["source"],
            target=data["target"],
            flow_volume=data["flow_volume"],
            is_bottleneck=data["is_bottleneck"],
            emissions=data["emissions"]
        ))

    return SimulationResponse(active_routes=annotated_links)


def run_widest_path_analysis(payload: GraphPayload) -> WidestPathResponse:
    G = nx.DiGraph()
    super_source = "SUPER_SOURCE"
    super_sink = "SUPER_SINK"
    
    G.add_node(super_source)
    G.add_node(super_sink)
    
    node_in_map = {}
    node_out_map = {}
    
    for node in payload.nodes:
        in_n = f"{node.id}_IN" if (node.capacity is not None and node.capacity > 0) else node.id
        out_n = f"{node.id}_OUT" if (node.capacity is not None and node.capacity > 0) else node.id
        node_in_map[node.id] = in_n
        node_out_map[node.id] = out_n
        
        if node.capacity is not None and node.capacity > 0:
            G.add_edge(in_n, out_n, capacity=node.capacity, id=f"fac_limit_{node.id}")
            
        if node.demand < 0:
            G.add_edge(super_source, out_n, capacity=float('inf'))
        elif node.demand > 0:
            G.add_edge(in_n, super_sink, capacity=float('inf'))
            
    for edge in payload.links:
        src = node_out_map.get(edge.source, edge.source)
        tgt = node_in_map.get(edge.target, edge.target)
        G.add_edge(src, tgt, capacity=edge.capacity, id=edge.id)
        
    distances = {n: -1 for n in G.nodes}
    distances[super_source] = float('inf')
    pq = [(-float('inf'), super_source)]
    came_from = {}
    
    while pq:
        cap, current = heapq.heappop(pq)
        cap = -cap
        
        if cap < distances[current]:
            continue
            
        if current == super_sink:
            break
            
        for neighbor in G.neighbors(current):
            edge_cap = G[current][neighbor]['capacity']
            new_cap = min(cap, edge_cap)
            if new_cap > distances.get(neighbor, -1):
                distances[neighbor] = new_cap
                came_from[neighbor] = current
                heapq.heappush(pq, (-new_cap, neighbor))
                
    if super_sink not in came_from:
        return WidestPathResponse(error="No path exists between any source and sink.")
        
    path_edges = []
    curr = super_sink
    while curr != super_source:
        prev = came_from[curr]
        edge_data = G.get_edge_data(prev, curr)
        if 'id' in edge_data:
            path_edges.append(edge_data['id'])
        curr = prev
        
    path_edges.reverse()
    return WidestPathResponse(
        path=path_edges,
        bottleneck_capacity=int(distances[super_sink]) if distances[super_sink] != float('inf') else None
    )