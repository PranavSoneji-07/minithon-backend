from pydantic import BaseModel
from typing import List, Optional

class NodeInfo(BaseModel):
    id: str
    type: str
    demand: int
    capacity: Optional[int] = None

class EdgeInfo(BaseModel):
    id: str
    source: str
    target: str
    capacity: int
    distance_km: float
    base_emissions_factor: float

class GraphPayload(BaseModel):
    nodes: List[NodeInfo]
    links: List[EdgeInfo]

class AnnotatedLink(BaseModel):
    id: str
    source: str
    target: str
    flow_volume: int
    is_bottleneck: bool
    emissions: float

class SimulationResponse(BaseModel):
    active_routes: Optional[List[AnnotatedLink]] = None
    error: Optional[str] = None

class WidestPathResponse(BaseModel):
    path: Optional[List[str]] = None
    bottleneck_capacity: Optional[int] = None
    error: Optional[str] = None
