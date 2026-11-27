from fastapi import APIRouter
from app.models.schemas import GraphPayload, SimulationResponse, WidestPathResponse
from app.services.simulator import run_simulation_logic, run_widest_path_analysis

router = APIRouter()

@router.post("/simulate", response_model=SimulationResponse)
def run_simulation(payload: GraphPayload):
    """
    Executes the deterministic Flow Network simulation on a stateless graph payload.
    """
    return run_simulation_logic(payload)

@router.post("/analyze/widest-path", response_model=WidestPathResponse)
def get_widest_path(payload: GraphPayload):
    """
    Finds the Widest Path (Bottleneck Shortest Path) to identify the route with the maximum minimum capacity.
    """
    return run_widest_path_analysis(payload)
