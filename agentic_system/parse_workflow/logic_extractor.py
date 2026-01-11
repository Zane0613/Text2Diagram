
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import KnowledgeGraph
from agentic_system.parse_workflow.prompts.logic_extractor import (
    logic_extractor_prompt,
    logic_extractor_task_prompt
)

logger = logging.getLogger(__name__)

class LogicExtractorAgent(BaseAgent):
    """
    Agent responsible for transforming raw text into a comprehensive, layered, and hierarchical concept map.
    Unifies Discourse Analyzer, Concept Canonicalizer, Relation Inducer, and Hierarchy Builder.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=logic_extractor_prompt, 
            task_prompt=logic_extractor_task_prompt, 
            **kwargs
        )

    def run(self, text: str) -> KnowledgeGraph:
        """
        Run the Logic Extractor Agent.
        
        Args:
            text: The text to analyze.
            
        Returns:
            KnowledgeGraph: The generated knowledge graph.
        """
        logger.info("Running Logic Extractor Agent...")
        
        # Prepare prompt input
        input_dict = {"input_text": text}
        
        # Invoke LLM
        output = self.invoke(input_dict)
        
        # Validate output using Pydantic
        validated_output = KnowledgeGraph.model_validate(output)
        
        logger.info("Logic Extractor Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    # python -m agentic_system.parse_workflow.logic_extractor
    from core.llm_factory import LLMFactory
    from config.loader import load_config

    config = load_config(config_name="test", config_module="config")
    model = LLMFactory.from_config(config.llm)
    agent = LogicExtractorAgent(model)
    
    # Use a sample text or read from file
    sample_text = "Curriculum Learning (CL) is a training strategy that introduces data samples in a meaningful order, typically from easy to hard. This process optimizes the training process and improves generalization."
    
    result = agent.run(sample_text)
    print(result)
