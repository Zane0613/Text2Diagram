import json
import logging
from typing import Any, Dict, List, Tuple

from langchain_core.language_models import BaseChatModel
from knowledge_search.core.base_agent import BaseAgent

from knowledge_search.prompts.guideline_extractor import (
    GUIDELINE_EXTRACTOR_PROMPT
)

logger = logging.getLogger(__name__)

class GuidelineExtractorAgent(BaseAgent):
    """
    Agent responsible for merging multiple strategy entries with the same tags
    into a single consolidated entry.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt="You are a strict JSON output generator.", 
            task_prompt=GUIDELINE_EXTRACTOR_PROMPT, 
            **kwargs
        )

    def run(self, domain: str, diagram_type: str, items: List[Dict]) -> Dict[str, Any]:
        """
        Args:
            domain: The domain string.
            diagram_type: The diagram type string.
            items: List of knowledge dicts.
        """
        # 1. Serialize items
        simplified_items = []
        for item in items:
            simplified_items.append({
                "title": item.get("title", ""),
                "description": item.get("description", ""),
                "content": item.get("content", "")
            })
        
        items_str = json.dumps(simplified_items, indent=2)

        # 2. Prepare inputs
        input_dict = {
            "domain": domain,
            "diagram_type": diagram_type,
            "strategy_items": items_str
        }
        
        # 3. Invoke LLM
        output = self.invoke(input_dict)

        # 4. Parse JSON
        return output