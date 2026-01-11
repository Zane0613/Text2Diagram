import os
import json
from typing import Dict, List, Any


from .retrieval_filter import RetrievalFilter
from .utils.format_memory import print_retrieval_results

from .diagram_design_memory import DiagramDesignMemory
from .diagram_design_retriever import DiagramDesignRetriever


class MemoryStorageWorkflow:

    def __init__(
            self, 
            raw_memory_dir: str, 
            vector_db_path: str = "./data/vector_databases/design_knowledge",
            embedding_model_name: str = "Qwen/Qwen3-Embedding-0.6B"
        ) -> None:
        self.raw_memory_dir = raw_memory_dir
        self.vector_db_path = vector_db_path
        self.embedding_model_name = embedding_model_name
        self.design_memory = DiagramDesignMemory(
            vector_db_path=vector_db_path, embedding_model_name=embedding_model_name)
        self.knowledge_type_to_folders = {
            "guideline": "guideline.json",
            "principle": "principle.json",
            "samples": "samples.json",
            "strategy": "strategy.json",
        }

    def load_knowledge_items(self, folder_path: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Load knowledge items from separate JSON files per type within the folder.
        Supports two JSON layouts per file:
          1) A bare list of items
          2) An object with a single array field, e.g. {"guideline": [...]}, {"principles": [...]}
        Expected files: guideline.json, principle.json, samples.json, strategy.json.
        """
        file_mapping = {
            "guideline": "guideline.json",
            "principle": "principle.json",
            "samples": "samples.json",
            "strategy": "strategy.json",
        }

        # Accept both singular and plural keys when data is an object
        data_keys = {
            "guideline": ["guideline", "guidelines"],
            "principle": ["principle", "principles"],
            "samples": ["samples", "sample"],
            "strategy": ["strategy", "strategies"],
        }

        all_knowledge_items: Dict[str, List[Dict[str, Any]]] = {
            "guideline": [],
            "principle": [],
            "samples": [],
            "strategy": [],
        }

        any_file_found = False

        for design_type, filename in file_mapping.items():
            data_file = os.path.join(folder_path, filename)
            if not os.path.exists(data_file):
                print(f"Skipping {design_type}: file not found at {data_file}")
                continue

            any_file_found = True
            with open(data_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Normalize data to a list of items
            items_raw: List[Dict[str, Any]] = []
            if isinstance(data, list):
                items_raw = data
            elif isinstance(data, dict):
                # Pick the first matching array field based on allowed keys
                matched = False
                for key in data_keys.get(design_type, []):
                    if key in data and isinstance(data[key], list):
                        items_raw = data[key]
                        matched = True
                        break
                if not matched:
                    raise ValueError(
                        f"Expected a list or a keyed list (one of {data_keys.get(design_type, [])}) in {data_file}, got {type(data).__name__}"
                    )
            else:
                raise ValueError(f"Expected a list or object in {data_file}, got {type(data).__name__}")

            processed_items: List[Dict[str, Any]] = []
            for i, item in enumerate(items_raw):
                if not isinstance(item, dict):
                    continue
                if "id" not in item:
                    item["id"] = f"{design_type}_{i}"
                item.setdefault("design_type", design_type)
                processed_items.append(item)

            all_knowledge_items[design_type].extend(processed_items)
            print(f"Loaded {len(processed_items)} items for type {design_type} from {data_file}")

        if not any_file_found:
            raise FileNotFoundError(f"No knowledge files found in {folder_path}. Expected one of: {list(file_mapping.values())}")

        return all_knowledge_items

    def run_store_memory(self) -> None:
        """
        Load and store all social knowledge corpus data into the vector database.
        """
        print(f"Storing corpus from {self.raw_memory_dir} to {self.vector_db_path}")

        # Load knowledge items from each folder
        all_knowledge_items = self.load_knowledge_items(self.raw_memory_dir)
        # Store all items for each knowledge type
        for design_type, all_items in all_knowledge_items.items():
            if not all_items:
                print(f"Skipping {design_type} - no items found")
                continue
            self.design_memory.save_design_memory(all_items, design_type)
            print(f"Storing {len(all_items)} items of type {design_type}")
        # Show final stats
        stats = self.design_memory.get_design_layer_stats()
        for k_type, stat in stats.items():
            print(f"  {k_type}: {stat.get('count', 0)} items")


if __name__ == "__main__":
    raw_memory_dir = "./data"
    # vector_db_dir = "./data/vector_databases/social_knowledge"
    vector_db_dir = "./data/vector_databases/diagram_knowledge_test"
    embedding_model_name = "Qwen/Qwen3-Embedding-0.6B"

    # embedding_model_name = "sentence-transformers/all-MiniLM-L6-v2"

    test_filters = {
        "guideline": {"options": ["machine_learning", "workflow"], "operation": "OR"},
    }
    retrieval_filter = RetrievalFilter.from_dict(test_filters)

    workflow = MemoryStorageWorkflow(
        raw_memory_dir=raw_memory_dir, 
        vector_db_path=vector_db_dir,
        embedding_model_name=embedding_model_name
    )
    workflow.run_store_memory()
    memory = workflow.design_memory
    # vector_db = memory.get_vector_db("knowledge") 
    # # 取出足够多的向量
    # raw = vector_db._collection.get(
    #     include=["metadatas", "embeddings", "documents"],  # documents 对应 page_content
    #     limit=100  # 想看多少就设多大
    # )

    # for meta in raw["metadatas"]:
    #     original = json.loads(meta.get("original_json_data", "{}"))
    #     print("memory:",json.dumps(original, indent=2, ensure_ascii=False))
    # corpus = DiagramDesignMemory(vector_db_path=vector_db_dir)
    # BASIC QUERIES (updated to use new API)
    
    query_text = "Consistency builds trust and enables rapid scanning. When a color, shape, or style is used consistently, it becomes a reliable signal."
    print("\n--- Direct Similarity Queries ---")
    for kt in ["guideline", "principle", "samples", "strategy"]:
        print(f"{kt.upper()} Retrieval:")
        try:
            docs = memory.search_design_item(query_text, design_layer=kt, top_k=3, filters=retrieval_filter.to_langchain_format())
            print(f"[{kt.upper()}] Query: {query_text}")
            print_retrieval_results(docs, limit=3)
        except Exception as e:
            print(f"  Error querying {kt}: {e}")
            import traceback
            traceback.print_exc()
    
    # ADVANCED RETRIEVAL USING RETRIEVER
    print("\n--- Unified Retriever Queries ---")
    retriever = DiagramDesignRetriever(memory, verbose=True)
    print("✓ DiagramDesignRetriever initialized successfully")
    
    print("\n--- Testing enriched retrieval ---")
    user_query = query_text
    retrieval_filter = RetrievalFilter.from_dict(test_filters)
    retrieval_filter_langchain = retrieval_filter.to_langchain_format()
    query_types = ["guideline", "principle", "samples", "strategy"]
    enriched_res = retriever.retrieve_knowledge(user_query, types=query_types, top_k=2, filters= retrieval_filter_langchain, score_threshold=0.0)
    for query_type in query_types:
        print(f"{query_type.upper()} Retrieval:")
        result_docs = enriched_res.get(query_type, [])
        print_retrieval_results(result_docs, limit=3, save_path=None)
    
    