import uuid
from typing import Dict, Any, Optional, Iterable


def generate_tldraw_id(prefix: str = "shape") -> str:
    """生成符合 Tldraw 格式的 ID"""
    return f"{prefix}:{str(uuid.uuid4()).replace('-', '')[:20]}"


def get_next_index(current_index: str) -> str:
    """简单的 Tldraw index 生成逻辑"""
    return "b" + str(uuid.uuid4())[:5]


def _iter_concept_nodes(concept_hierarchy: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    """遍历 concept_hierarchy 中的所有成员 node 结构。"""
    for group in concept_hierarchy.get("groups", []):
        for member in group.get("members", []):
            if member.get("kind") == "node":
                node = member.get("node") or {}
                yield node


def resolve_label_from_node_ref(concept_hierarchy: Dict[str, Any], node_ref: str) -> Optional[str]:
    """根据 relations 里的 node_id (例如 N3) 找到对应的 label。"""
    for node in _iter_concept_nodes(concept_hierarchy):
        if node.get("node_id") == node_ref:
            print("found label", node.get("label"))
            return node.get("label")
    return None


def _normalize_text(text: Optional[str]) -> Optional[str]:
    """对 TLDraw 中的文本做简单归一化：去首尾空格、合并换行与多余空格。"""
    if text is None:
        return None
    # 将所有换行替换为空格，并按空白拆分后再用单个空格连接
    return " ".join(text.replace("\n", " ").split()).strip()


def find_shape_id(store: Dict[str, Any], node_ref: str, concept_hierarchy: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """根据节点引用在 snapshot store 中查找对应 shape ID。

    逻辑：
    1. 若提供 concept_hierarchy，则先用 node_ref 作为 node_id 在其中找到 label；
    2. 再在 store 中寻找 label 匹配的 shape：
       - 优先匹配 props.text == label 的 shape；
       - 否则退回旧逻辑："shape:node_{label.lower()}" / "shape:node_{node_ref.lower()}"。
    """

    label: Optional[str] = None
    if concept_hierarchy is not None:
        label = resolve_label_from_node_ref(concept_hierarchy, node_ref)

    # 1) 先用 label 在 store 里找文字节点
    if label:
        normalized_label = _normalize_text(label) or label
        for sid, shape in store.items():
            if not isinstance(shape, dict):
                continue
            if shape.get("type") != "text" and shape.get("type") != "geo":
                # 只在常见的带文本的 shape 里查找
                continue
            props = shape.get("props", {}) or {}
            shape_text = _normalize_text(props.get("text"))
            if shape_text == normalized_label:
                return sid

        # 2) 若没找到，尝试按照 label 走一遍旧的命名约定
        target_by_label = f"shape:node_{label.lower()}"
        if target_by_label in store:
            return target_by_label

    # 3) 再退回到旧逻辑，直接把 node_ref 当作原来的引用
    target = f"shape:node_{node_ref.lower()}"
    if target in store:
        return target
    return None
