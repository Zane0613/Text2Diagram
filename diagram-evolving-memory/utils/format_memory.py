import json
from typing import Any, Dict, List, Union


def print_retrieval_results(results: Any, limit: int = 3, save_path: str | None = None):
    docs, metas, dists, ids = [], [], [], []
    if isinstance(results, list):
        # Handle LangChain's List[Document] format
        for doc in results:
            if hasattr(doc, 'page_content'):
                docs.append(doc.page_content)
                meta = getattr(doc, 'metadata', {})
                metas.append(meta)
                # LangChain retrievers don't consistently provide score or id on the Document object
                # We'll try to get them from metadata if they exist.
                dists.append(meta.get('score', 0.0))
                ids.append(meta.get('id', None))
    elif isinstance(results, dict):
        # Handle the dictionary format, e.g., from ChromaDB client
        docs_list = results.get("documents", [])
        docs = docs_list[0] if docs_list and isinstance(docs_list[0], list) else docs_list
        
        metas_list = results.get("metadatas", [])
        metas = metas_list[0] if metas_list and isinstance(metas_list[0], list) else metas_list
        
        dists_list = results.get("distances", [])
        dists = dists_list[0] if dists_list and isinstance(dists_list[0], list) else dists_list
        
        ids_list = results.get("ids", [])
        ids = ids_list[0] if ids_list and isinstance(ids_list[0], list) else ids_list
    
    if not docs:
        print("  (no results)")
        return
        
    # Ensure we have lists to iterate over to avoid errors
    metas = metas or ([{}] * len(docs))
    dists = dists or ([0.0] * len(docs))
    ids = ids or ([None] * len(docs))

    serialized: List[Dict[str, Any]] = []

    for i, (doc, meta, dist, _id) in enumerate(zip(docs, metas, dists, ids)):
        if i >= limit:
            break
        snippet = str(doc)[:120].replace("\n", " ")
        print(f"-" * 80)
        print(f"{i+1}. id={_id} | score={dist:.4f}")
        print(f"    {snippet}...")
        if meta.get("knowledge_type"):
            print(f"type={meta['knowledge_type']} skills_flags="
                  f"{[k for k,v in meta.items() if k.startswith('social_skill_') and v]}")

        serialized.append({
            "id": _id,
            "score": dist,
            "snippet": snippet,
            "doc": doc,
            "metadata": meta,
        })

    if save_path and serialized:
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(serialized, f, ensure_ascii=True, indent=2)



def stringify_knowledge_item(knowledge_item: Dict[str, Any]) -> str:
    """
    Converts a knowledge item dictionary to a readable string format.
    """
    knowledge_item_text = ""

    parts = []
    if 'id' in knowledge_item:
        parts.append(f"id={knowledge_item['id']}")
    if 'knowledge_type' in knowledge_item:
        parts.append(f"type={knowledge_item['knowledge_type']}")
    if 'text' in knowledge_item:
        text_snippet = str(knowledge_item['text'])[:100].replace("\n", " ")
        parts.append(f"text='{text_snippet}...'")
    
    # Include social skill flags if present
    skill_flags = [k for k, v in knowledge_item.items() if k.startswith('social_skill_') and v]
    if skill_flags:
        parts.append(f"skills_flags={skill_flags}")
    
    return " | ".join(parts)