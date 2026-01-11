import os
import sys
import copy
import json
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import chromadb
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, TYPE_CHECKING, Optional
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_community.vectorstores.utils import filter_complex_metadata


class DiagramDesignMemory:
    """
    Manages the persistent storage for design knowledge memory using LangChain's ChromaDB integration.
    Supports four types of knowledge: Guideline, Principle, Samples, Strategy.
    Each type has its own dedicated vector store with embedded SentenceTransformer integration.
    """
    def __init__(self, vector_db_path="./data/knowledge", embedding_model_name='Qwen/Qwen3-Embedding-0.6B'):
        print(f"Initializing DiagramDesignMemory with LangChain ChromaDB and {embedding_model_name}...")
        self.vector_db_path = vector_db_path
        
        # Initialize LangChain embedding model using the updated HuggingFaceEmbeddings
        self.embedding_function = HuggingFaceEmbeddings(model_name=embedding_model_name)
        
        # Initialize separate vector stores for each knowledge type using LangChain
        self.design_layers = {
            "guideline": {
                "vector_db": Chroma(
                    collection_name="guideline",
                    embedding_function=self.embedding_function,
                    persist_directory=f"{vector_db_path}/guideline"
                ),
                "collection_name": "guideline",
                "description": "Authoritative guidance for diagram design"
            },
            "principle": {
                "vector_db": Chroma(
                    collection_name="principle",
                    embedding_function=self.embedding_function,
                    persist_directory=f"{vector_db_path}/principle"
                ),
                "collection_name": "principle", 
                "description": "Core design principles and best practices"
            },
            "samples": {
                "vector_db": Chroma(
                    collection_name="samples",
                    embedding_function=self.embedding_function,
                    persist_directory=f"{vector_db_path}/samples"
                ),
                "collection_name": "samples",
                "description": "Concrete examples illustrating design concepts"
            },
            "strategy": {
                "vector_db": Chroma(
                    collection_name="strategy",
                    embedding_function=self.embedding_function,
                    persist_directory=f"{vector_db_path}/strategy"
                ),
                "collection_name": "strategy",
                "description": "High-level strategies and workflows"
            }
        }
        
        # Keep backward compatibility with direct embedding model access
        self.embedding_model = SentenceTransformer(embedding_model_name)
        print("DiagramDesignMemory initialized successfully with LangChain ChromaDB integration.")

    def _normalize_design_layer(self, design_layer: str) -> str:
        """Normalize user-provided design_layer aliases to canonical keys."""
        aliases = {
            "guideline": "guideline",
            "guidelines": "guideline",
            "principle": "principle",
            "principles": "principle",
            "sample": "samples",
            "samples": "samples",
            "strategy": "strategy",
            "strategies": "strategy",
            "knowledge": "guideline",
        }
        return aliases.get(design_layer.strip().lower(), design_layer)

    def get_vector_db(self, design_layer="guideline"):
        """
        Get a LangChain ChromaDB vector store for the specified knowledge type.
        
        Args:
            design_layer (str): Type of knowledge collection to retrieve ("guideline", "principle", "samples", "strategy")
            
        Returns:
            Chroma: LangChain ChromaDB vector store object
        """
        normalized_layer = self._normalize_design_layer(design_layer)
        if normalized_layer not in self.design_layers:
            raise ValueError(f"Invalid design_layer. Must be one of: {list(self.design_layers.keys())}")
            
        return self.design_layers[normalized_layer]["vector_db"]

    def _prepare_metadata_for_chromadb(self, metadata: Dict[str, Any], original_item_data: Dict[str, Any] = None, design_layer: str = "guideline"):
        """
        Prepare metadata for ChromaDB by converting lists and complex objects to individual boolean flags for compatibility.
        Also stores the full original item as a JSON string for future parsing.
        
        Args:
            metadata (dict): Original metadata dictionary (e.g., the 'tags' part of your item)
            original_item_data (dict): The complete original item for JSON storage
            
        Returns:
            dict: ChromaDB-compatible metadata with complex types converted to simple flags
        """
        prepared_metadata = {}
        
        # Store original JSON data if provided
        if original_item_data:
            prepared_metadata['original_json_data'] = json.dumps(original_item_data)
        
        # Copy basic metadata fields directly from the provided 'metadata' (which is usually the 'tags' dict)
        for key, value in metadata.items():
            if not isinstance(value, (list, dict)):
                prepared_metadata[key] = value

        diagram_tag_keys = ["domain", "diagram_type", "source", "agent"]
        prefix = design_layer.strip().lower()

        for tag_key in diagram_tag_keys:
            if tag_key in metadata and isinstance(metadata[tag_key], list):
                for v in metadata[tag_key]:
                    if isinstance(v, str):
                        normalized_value = v.strip().lower().replace(" ", "_")
                        meta_key = f"{prefix}_{tag_key}_{normalized_value}"
                        print(f"Adding metadata flag: {meta_key}=True")
                        prepared_metadata[meta_key] = True
                    else:
                        print(
                            f"Warning: Non-string value in tags['{tag_key}']: {v}. Skipping for flag conversion."
                        )

        
        return prepared_metadata


    def preprocess_design_item(self, item: Dict[str, Any], design_layer: str = "guideline") -> Document:
        """
        Preprocess a knowledge item to ensure it has the required structure for storage.
        
        Args:
            item (dict): Original knowledge item dictionary

        Returns:
            Document: LangChain Document object ready for storage
        """
        design_layer = self._normalize_design_layer(design_layer)
        item_id = str(item['id'])
        metadata = item.get('tags', {})

        # Prepare metadata for ChromaDB compatibility, including the original JSON string
        prepared_metadata = self._prepare_metadata_for_chromadb(metadata, item, design_layer=design_layer)
        print(f"Prepared metadata for item {item_id}: {prepared_metadata.keys()}")
        prepared_metadata['id'] = item_id
        prepared_metadata['design_layer'] = design_layer
        prepared_metadata['title'] = item.get('title', '')
            
        # Clear the content
        content = copy.deepcopy(item)
        other_keys = [
            'tags', 'id',
        ]
        for key in other_keys:
            if key in content:
                content.pop(key)
        # Create LangChain Document
        doc = Document(
            id=item_id,
            page_content=json.dumps(content),
            metadata=prepared_metadata
        )

        return doc

    def add_design_item(self, item, design_layer="guideline"):
        """
        Add a single knowledge item using LangChain's vector store interface.
        
        Args:
            item (dict): The knowledge item dictionary
            design_layer (str): Type of knowledge - "guideline", "principle", "samples", or "strategy"
        """
        normalized_layer = self._normalize_design_layer(design_layer)
        if normalized_layer not in self.design_layers:
            raise ValueError(f"Invalid design_layer. Must be one of: {list(self.design_layers.keys())}")
            
        vector_db = self.design_layers[normalized_layer]["vector_db"]
        
        # Create LangChain Document
        doc = self.preprocess_design_item(item, design_layer=design_layer)
        
        vector_db.add_documents([doc], ids=[doc.metadata['id']])

        print(f"{design_layer.replace('_', ' ').title()} item {doc.metadata['id']} added successfully using LangChain.")

    def save_design_memory(self, memory: List[Dict[str, Any]], design_layer: str):
        """
        Save design knowledge memory to appropriate ChromaDB collection using LangChain interface.
        
        Args:
            memory (list): List of knowledge items with content and metadata
            design_layer (str): Type of knowledge - "guideline", "principle", "samples", or "strategy"
        """
        normalized_layer = self._normalize_design_layer(design_layer)
        if normalized_layer not in self.design_layers:
            raise ValueError(f"Invalid design_layer. Must be one of: {list(self.design_layers.keys())}")
            
        knowledge_config = self.design_layers[normalized_layer]
        vector_db = knowledge_config["vector_db"]
        collection_name = knowledge_config["collection_name"]
        
        print(f"\n--- Saving {design_layer.replace('_', ' ').title()} to LangChain ChromaDB collection: '{collection_name}' ---")
        
        documents = []
        ids = []
        for i, item in enumerate(memory):
            doc = self.preprocess_design_item(item, design_layer=design_layer)
            documents.append(doc)
            ids.append(doc.metadata['id'])
        print("documents:",documents)
        # Add to vector store with specific IDs
        filtered_documents = filter_complex_metadata(documents)
        
        if not filtered_documents:
            print(f"No valid documents after metadata filtering for {design_layer.replace('_', ' ')}.")
            return

        # Ensure IDs match the filtered documents (important if some docs were filtered out)
        filtered_ids = [doc.metadata['id'] for doc in filtered_documents]
        vector_db.add_documents(filtered_documents, ids=filtered_ids)
        
        # Persist the changes
        print(f" Successfully saved/updated {len(filtered_documents)} {design_layer.replace('_', ' ')} items to {self.vector_db_path}.")

    def search_design_item(self, query_text: str, filters: Optional[Dict] = None, top_k: int = 5, score_threshold: float = 0.0, design_layer: str = "guideline"):
        """
        Search for knowledge items using LangChain's similarity search with optional metadata filtering.
        
        Args:
            query_text (str): Text query for semantic search
            filters (dict, optional): Metadata filters (no automatic filtering applied)
            top_k (int): Number of results to return
            score_threshold (float): Minimum similarity score threshold
            design_layer (str): Type of knowledge to search in ("guideline", "principle", "samples", "strategy")
            
        Returns:
            list[Document]: Matching documents with scores embedded in metadata
        """
        normalized_layer = self._normalize_design_layer(design_layer)
        if normalized_layer not in self.design_layers:
            raise ValueError(f"Invalid design_layer. Must be one of: {list(self.design_layers.keys())}")
            
        vector_db = self.design_layers[normalized_layer]["vector_db"]
        try:
            langchain_filters = filters
            docs_and_scores = vector_db.similarity_search_with_relevance_scores(
                query_text, 
                k=top_k,
                filter=langchain_filters,
                score_threshold=score_threshold,
            )
            # results = self._convert_langchain_results_to_chromadb_format(docs_and_scores)
            for doc, score in docs_and_scores:
                doc.page_content = json.loads(doc.page_content)
                doc.metadata['score'] = score
            docs = [doc for doc, score in docs_and_scores]
            return docs
            
        except Exception as e:
            print(f"LangChain search failed: {e}")
            return []

    def search_all_design_layers(self, query_text, filters=None, top_k_per_type=3):
        """
        Search across all knowledge types using LangChain's vector stores.
        
        Args:
            query_text (str): Text query for semantic search
            filters (dict, optional): Metadata filters (applied to all types)
            top_k_per_type (int): Number of results to return from each knowledge type
            
        Returns:
            dict: Combined search results with knowledge type labels
        """
        combined_results = {design_layer: [] for design_layer in self.design_layers.keys()}

        for design_layer in self.design_layers.keys():
            print(f"Searching in {design_layer.replace('_', ' ')} using LangChain...")
            docs = self.search_design_item(
                query_text=query_text,
                filters=filters,
                top_k=top_k_per_type,
                design_layer=design_layer
            )

            combined_results[design_layer] = docs or []

        return combined_results

    def delete_design_item(self, item_id, design_layer="guideline"):
        """
        Delete a knowledge item using LangChain's vector store interface.
        
        Args:
            item_id (str): Unique identifier for the knowledge item
            design_layer (str): Type of knowledge to delete from ("guideline", "principle", "samples", "strategy")
        """
        normalized_layer = self._normalize_design_layer(design_layer)
        if normalized_layer not in self.design_layers:
            raise ValueError(f"Invalid design_layer. Must be one of: {list(self.design_layers.keys())}")
            
        vector_db = self.design_layers[normalized_layer]["vector_db"]
        
        # Delete using LangChain's delete method
        vector_db.delete([str(item_id)])
        
        print(f"{design_layer.replace('_', ' ').title()} item {item_id} deleted successfully using LangChain.")

    def get_design_layer_stats(self):
        """
        Get statistics for each knowledge type collection using LangChain interface.
        
        Returns:
            dict: Statistics for each knowledge type
        """
        stats = {}
        
        for design_layer, config in self.design_layers.items():
            try:
                vector_db = config["vector_db"]
                # Get collection from underlying ChromaDB client
                # Ensure the collection exists and is not None before calling .count()
                collection = getattr(vector_db, '_collection', None)
                if collection:
                    count = collection.count()
                else:
                    count = 0 # Collection not initialized or found
                
                stats[design_layer] = {
                    "count": count,
                    "description": config["description"],
                    "collection_name": config["collection_name"],
                    "embedding_model": self.embedding_function.model_name
                }
            except Exception as e:
                stats[design_layer] = {
                    "count": 0,
                    "description": config["description"],
                    "collection_name": config["collection_name"],
                    "embedding_model": self.embedding_function.model_name,
                    "error": str(e)
                }
        
        return stats

    def _convert_filters_to_langchain(
        self,
        chromadb_filters: Dict[str, Any],
        design_layer: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Convert ChromaDB style filters to LangChain compatible filters that match
        the flattened metadata flags created in ``_prepare_metadata_for_chromadb``.
        
        Args:
            chromadb_filters (dict): ChromaDB style filters (e.g., {"domain": {"$in": ["workflow"]}})
            design_layer (str, optional): Limit conversion to a specific design layer
                prefix ("guideline", "principle", "samples", or "strategy"). Defaults to all
                layers so the resulting filter works for whichever vector store it is
                applied to.
            
        Returns:
            dict: LangChain compatible filters composed of boolean flags such as
                {"knowledge_domain_workflow": True}.
        """
        if not chromadb_filters:
            return {}

        diagram_tag_keys = {"domain", "diagram_type", "audience", "source", "agent"}

        def _normalize_layer_name(name: str) -> str:
            layer_alias = {
                "guidelines": "guideline",
                "guideline": "guideline",
                "principles": "principle",
                "principle": "principle",
                "samples": "samples",
                "sample": "samples",
                "strategies": "strategy",
                "strategy": "strategy",
            }
            normalized = name.strip().lower()
            return layer_alias.get(normalized, normalized)

        if design_layer:
            resolved_layer = _normalize_layer_name(design_layer)
            if resolved_layer not in self.design_layers:
                raise ValueError(
                    f"Invalid design_layer '{design_layer}'. Options: {list(self.design_layers.keys())}"
                )
            layer_prefixes = [resolved_layer]
        else:
            layer_prefixes = list(self.design_layers.keys())

        def _normalize_tag_value(raw: Any) -> Optional[str]:
            if raw is None:
                return None
            if isinstance(raw, str):
                token = raw
            elif isinstance(raw, dict):
                token = None
                for candidate in ("category_name", "name", "label", "value"):
                    candidate_value = raw.get(candidate)
                    if isinstance(candidate_value, str) and candidate_value.strip():
                        token = candidate_value
                        break
                if token is None:
                    return None
            else:
                token = str(raw)
            normalized = token.strip().lower().replace(" ", "_")
            return normalized or None

        def _extract_values(value: Any) -> tuple[Optional[List[Any]], str]:
            if isinstance(value, dict):
                if "$in" in value and isinstance(value["$in"], list):
                    return value["$in"], "or"
                if "$all" in value and isinstance(value["$all"], list):
                    return value["$all"], "and"
                if "$eq" in value:
                    return [value["$eq"]], "and"
                return (None, "and")
            if isinstance(value, list):
                return value, "or"
            if isinstance(value, str):
                return [value], "and"
            return (None, "and")

        def _build_tag_clause(tag_key: str, raw_value: Any) -> Optional[Dict[str, Any]]:
            extracted_values, mode = _extract_values(raw_value)
            if not extracted_values:
                return None

            normalized_values = []
            for entry in extracted_values:
                normalized = _normalize_tag_value(entry)
                if normalized:
                    normalized_values.append(normalized)
            if not normalized_values:
                return None

            per_value_nodes: List[Dict[str, Any]] = []
            for normalized in normalized_values:
                layer_nodes = [{f"{prefix}_{tag_key}_{normalized}": True} for prefix in layer_prefixes]
                if len(layer_nodes) == 1:
                    per_value_nodes.append(layer_nodes[0])
                else:
                    per_value_nodes.append({"$or": layer_nodes})

            if not per_value_nodes:
                return None

            if len(per_value_nodes) == 1:
                return per_value_nodes[0]

            return {"$and": per_value_nodes} if mode == "and" else {"$or": per_value_nodes}

        langchain_filters: Dict[str, Any] = {}
        and_conditions: List[Dict[str, Any]] = []

        for key, value in chromadb_filters.items():
            normalized_key = key.strip().lower().replace(" ", "_")

            if normalized_key in diagram_tag_keys:
                tag_clause = _build_tag_clause(normalized_key, value)
                if tag_clause:
                    and_conditions.append(tag_clause)
                    continue

            if not isinstance(value, (list, dict)):
                and_conditions.append({key: value})
            elif isinstance(value, dict) and (
                "$eq" in value or "$ne" in value or "$gt" in value or "$gte" in value or "$lt" in value or "$lte" in value
            ):
                and_conditions.append({key: value})  # Pass through standard ChromaDB operators directly

        if len(and_conditions) > 1:
            langchain_filters = {"$and": and_conditions}
        elif len(and_conditions) == 1:
            langchain_filters = and_conditions[0]

        return langchain_filters

    def _convert_langchain_results_to_chromadb_format(self, docs_and_scores: List[tuple]):
        """
        Convert LangChain search results to ChromaDB format for backward compatibility.
        
        Args:
            docs_and_scores (list): List of (Document, score) tuples from LangChain
            
        Returns:
            dict: ChromaDB-style results format
        """
        if not docs_and_scores:
            return {"documents": [[]], "metadatas": [[]], "distances": [[]], "ids": [[]]}
        
        documents = []
        metadatas = []
        distances = []
        ids = []
        
        for doc, score in docs_and_scores:
            documents.append(doc.page_content)
            metadatas.append(doc.metadata)
            distances.append(score)  # LangChain returns similarity scores; ChromaDB returns distances (lower is better)
                                    # If your original ChromaDB setup expected distance, you might need to transform score.
                                    # For now, assuming score directly.
            ids.append(doc.metadata.get('id', ''))
        
        return {
            "documents": [documents],
            "metadatas": [metadatas], 
            "distances": [distances],
            "ids": [ids]
        }
    
    # Adding back common LangChain search methods for direct use as in your test block
    def similarity_search(self, query: str, design_layer: str = "guideline", k: int = 4, **kwargs: Any) -> List[Document]:
        """
        Return docs most similar to query.
        """
        vector_db = self.get_vector_db(design_layer)
        return vector_db.similarity_search(query, k=k, **kwargs)

    def similarity_search_with_score(self, query: str, design_layer: str = "guideline", k: int = 4, **kwargs: Any) -> List[tuple[Document, float]]:
        """
        Return docs most similar to query, along with similarity scores.
        """
        vector_db = self.get_vector_db(design_layer)
        return vector_db.similarity_search_with_score(query, k=k, **kwargs)

    def max_marginal_relevance_search(self, query: str, design_layer: str = "guideline", k: int = 4, fetch_k: int = 20, lambda_mult: float = 0.5, **kwargs: Any) -> List[Document]:
        """
        Return docs selected using the maximal marginal relevance.
        """
        vector_db = self.get_vector_db(design_layer)
        return vector_db.max_marginal_relevance_search(
            query, k=k, fetch_k=fetch_k, lambda_mult=lambda_mult, **kwargs
        )

    # Legacy methods for backward compatibility
    def get_collection(self, design_layer="guideline"):
        """Legacy method - returns underlying ChromaDB collection"""
        vector_db = self.get_vector_db(design_layer)
        return vector_db._collection
