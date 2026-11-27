# Backend Implementation Plan: Deterministic Flow Engine

This plan outlines the steps to set up a production-ready, modular FastAPI backend for the simulation engine. 

## 1. Directory Structure

We will restructure the backend from a single file to a modular FastAPI architecture:

```text
minithon-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application and CORS setup
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py           # API endpoints (e.g., /api/simulate)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py          # Pydantic contracts (SimulationRequest, etc.)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── simulator.py        # Core NetworkX Min-Cost Max-Flow algorithms
├── requirements.txt
```

## 2. Component Details

### `app/models/schemas.py`
Contains all the Pydantic models defining the precise contract for the frontend (React/Deck.gl). This ensures inputs (sliders) and outputs (flattened graph data) are strictly validated.

### `app/services/simulator.py`
Encapsulates the NetworkX logic. It will:
- Initialize the directed graph (`nx.DiGraph()`).
- Implement the "Node Split Trick" for sorting facility capacity.
- Add physical edges with calculated weights (emissions/distance).
- Execute `nx.min_cost_flow(G)` and handle unfeasible scenarios.
- Parse the flow dictionary into the flattened array structure.

### `app/api/routes.py`
Defines the FastAPI routers. Connects the POST `/api/simulate` endpoint to the simulator service, mapping the request to the response model.

### `app/main.py`
The entry point that initializes FastAPI, includes the API router, and configures CORS so the React frontend can consume the API without cross-origin issues.

## 3. Execution Environment
- We will strictly use the `ml` conda environment for all terminal executions as requested.
- Execution command: `conda activate ml ; pip install -r requirements.txt ; uvicorn app.main:app --reload`
