
import logging
from typing import Dict, Any

from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel

from .logic_extractor import LogicExtractorAgent
from .state import WorkflowState

logger = logging.getLogger(__name__)


class ParseWorkflowOne:
    """Defines the unified workflow for parsing and processing text into a concept map using a single agent."""

    def __init__(self, model: BaseChatModel):
        """Initialize the parsing workflow with the unified agent."""
        # Initialize the unified agent
        self.logic_extractor = LogicExtractorAgent(model=model)
        self.workflow = self._build_workflow()

    def logic_extractor_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for LogicExtractorAgent."""
        try:
            text = state.text
            if not text:
                raise ValueError("No input text found in state.")
            
            # Run the unified agent
            output = self.logic_extractor.run(text)
            
            # Map the output to the state fields
            # Note: The schemas might differ slightly, so we dump the models to dicts
            # LogicExtractor returns KnowledgeGraph which has nodes, edges, hierarchy
            
            return {
                "concept_nodes": {"doc_id": output.doc_id, "nodes": [n.model_dump() for n in output.nodes]},
                "concept_edges": {"doc_id": output.doc_id, "edges": [e.model_dump() for e in output.edges]},
                "hierarchy": output.hierarchy.model_dump(),
                "current_stage": "logic_extractor",
                "logs": state.logs + ["LogicExtractorAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"LogicExtractorAgent failed: {e}")
            return {
                "errors": state.errors + [f"LogicExtractorAgent failed: {str(e)}"],
                "status": "failed"
            }

    def _build_workflow(self):
        """Construct the workflow graph with nodes and edges."""
        workflow = StateGraph(WorkflowState)
        
        workflow.add_node("logic_extractor", self.logic_extractor_node)

        workflow.set_entry_point("logic_extractor")
        workflow.add_edge("logic_extractor", END)
        return workflow.compile()


    def run(self, state: WorkflowState) -> WorkflowState:
        """Run the complete workflow.

        Args:
            state: Initial workflow state with configuration

        Returns:
            Completed workflow state with results
        """
        logger.info("Starting unified parse workflow...")

        result_dict = self.workflow.invoke(state)

        # Convert the result dict back to WorkflowState
        if isinstance(result_dict, dict):
            valid_keys = WorkflowState.model_fields.keys()
            filtered_dict = {k: v for k, v in result_dict.items() if k in valid_keys}
            result = WorkflowState(**filtered_dict)
        else:
            result = result_dict

        logger.info("Unified workflow completed successfully")
        return result


if __name__ == "__main__":
    # Example usage
    pass
