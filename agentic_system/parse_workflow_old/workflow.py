import logging
from typing import Dict, Any

from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel

from .discourse_analyzer import DiscourseAnalyzerAgent
from .concept_canonicalizer import ConceptCanonicalizerAgent
from .relation_inducer import RelationInducerAgent
from .view_synthesizer import ViewSynthesizerAgent
from .hierarchy_builder import HierarchyBuilderAgent
from .state import WorkflowState

logger = logging.getLogger(__name__)


class ParseWorkflow:
    """Defines the workflow for parsing and processing text into a concept map."""

    def __init__(self, model: BaseChatModel):
        """Initialize the parsing workflow with its stages."""
        # Initialize agents for each stage
        self.discourse_analyzer = DiscourseAnalyzerAgent(model=model)
        self.concept_canonicalizer = ConceptCanonicalizerAgent(model=model)
        self.relation_inducer = RelationInducerAgent(model=model)
        self.view_synthesizer = ViewSynthesizerAgent(model=model)
        self.hierarchy_builder = HierarchyBuilderAgent(model=model)
        self.workflow = self._build_workflow()

    def discourse_analyzer_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for DiscourseAnalyzerAgent."""
        try:
            text = state.text # state.input_text or state.text
            if not text:
                raise ValueError("No input text found in state.")
            
            output = self.discourse_analyzer.run(text)

            return {
                "discourse_output": output.model_dump(),
                "current_stage": "discourse",
                "logs": state.logs + ["DiscourseAnalyzerAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"DiscourseAnalyzerAgent failed: {e}")
            return {
                "errors": state.errors + [f"DiscourseAnalyzerAgent failed: {str(e)}"],
                "status": "failed"
            }

    def concept_canonicalizer_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for ConceptCanonicalizerAgent."""
        try:
            if not state.discourse_output:
                raise ValueError("Missing discourse_output.")
            
            output = self.concept_canonicalizer.run(state.discourse_output)

            return {
                "concept_nodes": output.model_dump(),
                "current_stage": "canonicalizer",
                "logs": state.logs + ["ConceptCanonicalizerAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"ConceptCanonicalizerAgent failed: {e}")
            return {
                "errors": state.errors + [f"ConceptCanonicalizerAgent failed: {str(e)}"],
                "status": "failed"
            }

    def relation_inducer_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for RelationInducerAgent."""
        try:
            if not state.discourse_output or not state.concept_nodes:
                raise ValueError("Missing discourse_output or concept_nodes.")
            
            output = self.relation_inducer.run(state.discourse_output, state.concept_nodes)
            
            return {
                "concept_edges": output.model_dump(),
                "current_stage": "relation",
                "logs": state.logs + ["RelationInducerAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"RelationInducerAgent failed: {e}")
            return {
                "errors": state.errors + [f"RelationInducerAgent failed: {str(e)}"],
                "status": "failed"
            }

    def view_synthesizer_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for ViewSynthesizerAgent."""
        try:
            if not state.concept_nodes or not state.concept_edges:
                raise ValueError("Missing concept_nodes or concept_edges.")
            
            output = self.view_synthesizer.run(state.concept_nodes, state.concept_edges)
            
            return {
                "concept_map": output.model_dump(),
                "current_stage": "synthesizer",
                "logs": state.logs + ["ViewSynthesizerAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"ViewSynthesizerAgent failed: {e}")
            return {
                "errors": state.errors + [f"ViewSynthesizerAgent failed: {str(e)}"],
                "status": "failed"
            }

    def hierarchy_builder_node(self, state: WorkflowState) -> Dict[str, Any]:
        """Adapter node for HierarchyBuilderAgent."""
        try:
            if not state.concept_map:
                raise ValueError("Missing concept_map.")
            
            output = self.hierarchy_builder.run(state.concept_map)
            
            return {
                "hierarchy": output.model_dump(),
                "current_stage": "hierarchy",
                "logs": state.logs + ["HierarchyBuilderAgent completed successfully."]
            }
        except Exception as e:
            logger.error(f"HierarchyBuilderAgent failed: {e}")
            return {
                "errors": state.errors + [f"HierarchyBuilderAgent failed: {str(e)}"],
                "status": "failed"
            }

    def _build_workflow(self):
        """Construct the workflow graph with nodes and edges."""
        workflow = StateGraph(WorkflowState)
        
        workflow.add_node("discourse_analyzer", self.discourse_analyzer_node)
        workflow.add_node("concept_canonicalizer", self.concept_canonicalizer_node)
        workflow.add_node("relation_inducer", self.relation_inducer_node)
        workflow.add_node("view_synthesizer", self.view_synthesizer_node)
        workflow.add_node("hierarchy_builder", self.hierarchy_builder_node)

        workflow.set_entry_point("discourse_analyzer")
        workflow.add_edge("discourse_analyzer", "concept_canonicalizer")
        workflow.add_edge("concept_canonicalizer", "relation_inducer")
        workflow.add_edge("relation_inducer", "view_synthesizer")
        workflow.add_edge("view_synthesizer", "hierarchy_builder")
        workflow.add_edge("hierarchy_builder", END)
        return workflow.compile()


    def run(self, state: WorkflowState) -> WorkflowState:
        """Run the complete workflow.

        Args:
            state: Initial workflow state with configuration

        Returns:
            Completed workflow state with results
        """
        logger.info("Starting parse workflow...")

        result_dict = self.workflow.invoke(state)

        # Convert the result dict back to WorkflowState
        if isinstance(result_dict, dict):
            valid_keys = WorkflowState.model_fields.keys()
            filtered_dict = {k: v for k, v in result_dict.items() if k in valid_keys}
            result = WorkflowState(**filtered_dict)
        else:
            result = result_dict

        logger.info("Workflow completed successfully")
        return result


if __name__ == "__main__":
    # Example usage
    pass