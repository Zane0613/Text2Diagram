from typing import Any, Dict, List, Optional
from pydantic import BaseModel

class WorkflowState(BaseModel):

    current_stage: str = "init"

    
    icon_location: str = "left" # left, right
    newline_metric: str = "median" # median, ratio, tail

    input_text: str = ""
    hierarchy: Optional[Dict[str, Any]] = None
    specification: Optional[Dict[str, Any]] = None
    layout_design: Optional[Dict[str, Any]] = None
    styling_design: Optional[Dict[str, Any]] = None
    layout_hypergraph: Optional[Dict[str, Any]] = None
    positions: Optional[Dict[str, List[float]]] = None
    snapshot_document: Optional[Dict[str, Any]] = None
    snapshot_with_arrows: Optional[Dict[str, Any]] = None

    def update_stage(self, stage: str, data):
        """Update workflow state after each agent execution."""
        self.current_stage = stage
        if stage == "shape":
            self.styling_design = data
        elif stage == "position":
            if isinstance(data, dict):
                if "positions" in data:
                    self.positions = data["positions"]
                if "snapshot" in data:
                    self.snapshot_document = data["snapshot"]
            else:
                self.positions = data
        elif stage == "snapshot":
            self.snapshot_document = data
        elif stage == "arrow":
            self.snapshot_with_arrows = data
            self.snapshot_document = data
        elif stage == "specification":
            self.specification = data
        elif stage == "layout":
            self.layout_design = data
        else:
            raise ValueError(f"Unknown stage name: {stage}")