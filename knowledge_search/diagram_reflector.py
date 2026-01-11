import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel
from knowledge_search.core.base_agent import BaseAgent

from knowledge_search.prompts.diagram_reflector import (
    DIAGRAM_REFLECTOR_PROMPT
)

logger = logging.getLogger(__name__)

class DiagramReflectorAgent(BaseAgent):

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt="", 
            task_prompt=DIAGRAM_REFLECTOR_PROMPT, 
            **kwargs
        )

    def run(self, text: str, domain: str, diagram_type: str, img_url: str, strategy_context: str) -> str:
        # Prepare prompt input
        input_dict = {
            "text": text,
            "domain": domain,
            "diagram_type": diagram_type,
            "img_url": img_url,
            "strategy_context": strategy_context
        }
        
        # Invoke LLM
        output = self.invoke(input_dict)

        return output
        

if __name__ == "__main__":
    # Simple test
    pass
