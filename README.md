# Deterministic Flow Engine API

A stateless FastAPI and NetworkX backend service for deterministic flow network simulation, minimum-cut bottleneck detection, and widest-path capacity analysis.

## Features

- **Min-Cost Max-Flow Simulation (`POST /api/simulate`)**: Computes optimal routing across a directed network using `networkx.max_flow_min_cost`, prioritizing maximum throughput first and minimizing emissions-weighted transport cost second.
- **Node Capacity Splitting**: Models intermediate node throughput limits (e.g., transfer or sorting facilities) by splitting capacitated nodes into `_IN` and `_OUT` sub-nodes connected by a facility-limit edge (`fac_limit_<node_id>`).
- **Min-Cut Bottleneck Detection**: Uses `networkx.minimum_cut` between super-source and super-sink nodes to flag active routes (`is_bottleneck: true`) that constrain overall network capacity.
- **Widest Path Analysis (`POST /api/analyze/widest-path`)**: Finds the single source-to-sink path with the maximum bottleneck (minimum edge/facility) capacity using a modified Dijkstra search.
- **CORS Enabled**: Configured with permissive `CORSMiddleware` (`allow_origins=["*"]`) for frontend integration.

## Tech Stack

- **FastAPI** — Web framework and OpenAPI schema generation
- **Uvicorn** — ASGI server
- **NetworkX** — Directed graph modeling, min-cost max-flow, and minimum-cut algorithms
- **Pydantic** — Request and response validation

## Project Structure

```text
minithon-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app initialization, CORS setup, and root route
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py           # /api/simulate and /api/analyze/widest-path endpoints
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic request/response models
│   └── services/
│       ├── __init__.py
│       └── simulator.py        # NetworkX flow, min-cut, and widest-path logic
├── main.py                     # Uvicorn dev server entry point (127.0.0.1:8000)
├── requirements.txt            # Python dependencies
├── test_sim.py                 # Standalone NetworkX sample topology script
└── implementation_plan.md      # Architecture notes
```

## Getting Started

### Prerequisites

- Python 3.10+ (or Conda environment, e.g., `ml`)

### Installation

```bash
# Optional: activate your conda or virtual environment
conda activate ml

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

Start the development server with auto-reload using either command:

```bash
python main.py
```

or:

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`, with interactive Swagger documentation at `http://127.0.0.1:8000/docs`.

## API Reference

### `GET /`

Health check endpoint confirming the service is running.

**Response:**

```json
{
  "message": "Flow Engine is running. Visit /docs for the interactive API documentation."
}
```

---

### `POST /api/simulate`

Runs a deterministic flow simulation on a stateless graph payload.

- **Source nodes**: `demand < 0` (supply magnitude is `-demand`)
- **Intermediate nodes**: `demand == 0` (if `capacity > 0`, node splitting enforces throughput)
- **Sink nodes**: `type == "sink"` with `demand > 0` representing sink capacity
- **Edge cost**: `round(distance_km * base_emissions_factor * 1000)`
- **Route emissions**: `flow_volume * distance_km * base_emissions_factor`

#### Request Body (`GraphPayload`)

```json
{
  "nodes": [
    { "id": "zone_a", "type": "source", "demand": -2500 },
    { "id": "transfer_1", "type": "transfer", "demand": 0, "capacity": 5000 },
    { "id": "landfill_1", "type": "sink", "demand": 2500 }
  ],
  "links": [
    {
      "id": "r_a_t1",
      "source": "zone_a",
      "target": "transfer_1",
      "capacity": 4000,
      "distance_km": 5.2,
      "base_emissions_factor": 1.2
    },
    {
      "id": "r_t1_l1",
      "source": "transfer_1",
      "target": "landfill_1",
      "capacity": 6000,
      "distance_km": 12.0,
      "base_emissions_factor": 1.0
    }
  ]
}
```

#### Response Body (`SimulationResponse`)

```json
{
  "active_routes": [
    {
      "id": "r_a_t1",
      "source": "zone_a",
      "target": "transfer_1_IN",
      "flow_volume": 2500,
      "is_bottleneck": false,
      "emissions": 15600.0
    },
    {
      "id": "fac_limit_transfer_1",
      "source": "transfer_1_IN",
      "target": "transfer_1_OUT",
      "flow_volume": 2500,
      "is_bottleneck": false,
      "emissions": 0.0
    },
    {
      "id": "r_t1_l1",
      "source": "transfer_1_OUT",
      "target": "landfill_1",
      "flow_volume": 2500,
      "is_bottleneck": false,
      "emissions": 30000.0
    }
  ],
  "error": null
}
```

---

### `POST /api/analyze/widest-path`

Finds the path between any source (`demand < 0`) and any sink (`demand > 0`) that maximizes the minimum capacity along the route.

#### Request Body

Accepts the same `GraphPayload` schema as `POST /api/simulate`.

#### Response Body (`WidestPathResponse`)

```json
{
  "path": ["r_a_t1", "fac_limit_transfer_1", "r_t1_l1"],
  "bottleneck_capacity": 4000,
  "error": null
}
```

If no valid path exists, `error` is populated with `"No path exists between any source and sink."`.

## Sample Script

A standalone NetworkX experiment script with a multi-zone sample topology is included at `test_sim.py` and can be run directly:

```bash
python test_sim.py
```
