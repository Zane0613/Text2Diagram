from typing import Any, Dict, List, Optional
import datetime
from pydantic import BaseModel, Field

class WorkflowState(BaseModel):

    current_stage: str = "init"

    # 流程中产生的数据
    hierarchy: Dict[str, Any] = None
    styling_guide: Dict[str, Any] = None  # JSON styling data with separated icon nodes

    def update_stage(self, stage: str, data):
        """Update workflow state after each agent execution."""
        self.current_stage = stage
        if stage == "hierarchy":
            self.hierarchy = data
        elif stage == "styling":
            self.styling_guide = data
        else:
            raise ValueError(f"Unknown stage name: {stage}")