from typing import Any, Dict, List, Optional
import datetime
from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    """
    Workflow state for the styling pipeline.

    Stages:
    1. init -> hierarchy (IconAdder)
    2. hierarchy -> specification (StylingSpecAgent)
    3. specification -> styling (StylingParamAgent)
    """

    current_stage: str = "init"

    # Input data
    input_text: str = ""  # Original input text

    # Data produced during workflow
    hierarchy: Dict[str, Any] = None  # From IconAdder (concept hierarchy with svg icons)
    specification: Dict[str, Any] = None  # From StylingSpecAgent (design decisions)
    styling_guide: Dict[str, Any] = None  # From StylingParamAgent (final TLDraw styling)

    def update_stage(self, stage: str, data):
        """
        Update workflow state after each agent execution.

        Args:
            stage: Stage name ("hierarchy", "specification", or "styling")
            data: Data to store for this stage
        """
        self.current_stage = stage
        if stage == "hierarchy":
            self.hierarchy = data
        elif stage == "specification":
            self.specification = data
        elif stage == "styling":
            self.styling_guide = data
        else:
            raise ValueError(f"Unknown stage name: {stage}")
