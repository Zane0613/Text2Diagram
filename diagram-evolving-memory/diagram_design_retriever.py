from typing import Dict, Any, List, TYPE_CHECKING, Optional, Union
import json
from langchain_huggingface import HuggingFaceEmbeddings
if TYPE_CHECKING:
    from .diagram_design_memory import DiagramDesignMemory


_EMPTY_RESULT = {"documents": [[]], "metadatas": [[]], "distances": [[]], "ids": [[]]}
_EMPTY_RESULT = []

class DiagramDesignRetriever:
    """
    Unified retrieval over standardized knowledge types: theory, case, scenario.
    Features:
      - Profile-aware semantic query synthesis
      - Multi-type, tag-only, conceptual similarity retrieval
      - Learning pathway assembly
      - Result parsing & formatting helpers
    """

    def __init__(
        self,
        design_memory: "DiagramDesignMemory",
        embedding_model_name: str = "Qwen/Qwen3-Embedding-0.6B",
        verbose: bool = True,
    ):
        self.design_memory = design_memory
        if embedding_model_name:
            try:
                self.embedding_model = HuggingFaceEmbeddings(model_name=embedding_model_name)
            except Exception as e:
                print(f"Error loading embedding model '{embedding_model_name}': {e}")
                self.embedding_model = None
        else:
            self.embedding_model = None
        self.verbose = verbose
        self.design_types = ["guideline", "principle", "samples", "strategy"]
        self.display_names = {
            "guideline": "Guideline",
            "principle": "Principle",
            "samples": "Sample",
            "strategy": "Strategy",
        }

    def get_design_stats(self) -> Dict[str, Any]:
        return self.design_memory.get_design_layer_stats()
    # ------------- Public Retrieval APIs -------------
    def retrieve_knowledge(
        self,
        query: Any,
        types: Optional[Union[str, list]] = "all",
        top_k: int = 5,
        score_threshold: float = 0.0,  # 0.0 to include all results
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        # Normalize 'types' into a concrete list of knowledge types
        if types is None or types == "all":
            design_types = self.design_types
        elif isinstance(types, str):
            self._validate_type(types)
            design_types = [types]
        elif isinstance(types, list):
            # Validate each provided type (supports single-item lists too)
            for kt in types:
                self._validate_type(kt)
            design_types = types if types else self.design_types
        else:
            raise ValueError("'types' must be 'all', a string, a list of strings, or None")
        return {
            kt: self._safe_search(
                query_text=query,
                filters=filters,
                top_k=top_k,
                score_threshold=score_threshold,
                design_layer=kt,
            )
            for kt in design_types
        }

    # ------------- Internal Helpers -------------

    def _safe_search(self, query_text=None, filters=None, top_k=5, score_threshold=0.0, design_layer=None, **kwargs):
        """
        Safe wrapper for knowledge searches with enhanced error handling.
        Handles both old and new calling patterns.
        
        Args:
            query_text: Search query string 
            filters: Optional filters for the search
            top_k: Maximum number of results to return
            score_threshold: Minimum relevance score (0.0 to include all results)
            knowledge_type: Type of knowledge to search ('knowledge', 'principle', 'sample')
            
        Returns:
            Dictionary with search results or empty result on error
        """
        try:
            # Use None as score_threshold to get all results, then filter manually if needed
            docs = self.design_memory.search_design_item(
                design_layer=design_layer,
                query_text=query_text,
                top_k=top_k,
                score_threshold=score_threshold,  # Let LangChain return all results
                filters=filters
            )

            filtered_docs = []
            for doc in docs:
                score = doc.metadata.get('score', 0.0)
                if score_threshold is not None and score < score_threshold:
                    continue
                filtered_docs.append(doc)

            return filtered_docs
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            # Log the full traceback for debugging
            print(f"Error in _safe_search for {design_layer}: {str(e)}")
            print(f"Full traceback:\n{error_details}")
            return _EMPTY_RESULT

    def _validate_type(self, design_layer: str):
        if design_layer not in self.design_types:
            raise ValueError(f"design_layer '{design_layer}' must be one of {self.design_types}")
        
