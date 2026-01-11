import argparse
import json
from copy import deepcopy
from typing import Dict, Any, List, Optional

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ..utils.tldraw_utils import generate_tldraw_id, get_next_index, find_shape_id


def _determine_edges(start_ele: Dict[str, Any], end_ele: Dict[str, Any]):
    sx = start_ele.get("x", 0)
    sy = start_ele.get("y", 0)
    sw = (start_ele.get("props", {}) or {}).get("w", 100)
    sh = (start_ele.get("props", {}) or {}).get("h", 100)

    ex = end_ele.get("x", 0)
    ey = end_ele.get("y", 0)
    ew = (end_ele.get("props", {}) or {}).get("w", 100)
    eh = (end_ele.get("props", {}) or {}).get("h", 100)

    start_center_x = sx + sw / 2
    start_center_y = sy + sh / 2
    end_center_x = ex + ew / 2
    end_center_y = ey + eh / 2

    dx = start_center_x - end_center_x
    dy = start_center_y - end_center_y

    left_to_right_distance = (sx - (ex + ew))
    right_to_left_distance = -((sx + sw) - ex)
    top_to_bottom_distance = (sy - (ey + eh))
    bottom_to_top_distance = -((sy + sh) - ey)

    start_edge = "right"
    end_edge = "left"

    if dx > 0 and dy > 0:
        if left_to_right_distance > top_to_bottom_distance:
            start_edge, end_edge = 'left', 'right'
        else:
            start_edge, end_edge = 'top', 'bottom'
    elif dx < 0 and dy > 0:
        if right_to_left_distance > top_to_bottom_distance:
            start_edge, end_edge = 'right', 'left'
        else:
            start_edge, end_edge = 'top', 'bottom'
    elif dx > 0 and dy < 0:
        if left_to_right_distance > bottom_to_top_distance:
            start_edge, end_edge = 'left', 'right'
        else:
            start_edge, end_edge = 'bottom', 'top'
    elif dx < 0 and dy < 0:
        if right_to_left_distance > bottom_to_top_distance:
            start_edge, end_edge = 'right', 'left'
        else:
            start_edge, end_edge = 'bottom', 'top'
    elif dx == 0 and dy > 0:
        start_edge, end_edge = 'top', 'bottom'
    elif dx == 0 and dy < 0:
        start_edge, end_edge = 'bottom', 'top'
    elif dx > 0 and dy == 0:
        start_edge, end_edge = 'left', 'right'
    elif dx < 0 and dy == 0:
        start_edge, end_edge = 'right', 'left'

    return start_edge, end_edge


def _get_edge_center(ele: Dict[str, Any], edge: str):
    x = ele.get('x', 0)
    y = ele.get('y', 0)
    props = ele.get('props', {}) or {}
    w = props.get('w', 100)
    h = props.get('h', 100)

    if edge == 'left':
        return {'x': x, 'y': y + h / 2}
    if edge == 'right':
        return {'x': x + w, 'y': y + h / 2}
    if edge == 'top':
        return {'x': x + w / 2, 'y': y}
    if edge == 'bottom':
        return {'x': x + w / 2, 'y': y + h}
    return {'x': x + w, 'y': y + h / 2}


def _make_normalized_anchor(point: Dict[str, float], target: Dict[str, Any]):
    tx = target.get('x', 0)
    ty = target.get('y', 0)
    tprops = target.get('props', {}) or {}
    tw = tprops.get('w', 100)
    th = tprops.get('h', 100)
    if tw == 0:
        tw = 1
    if th == 0:
        th = 1
    nx = (point['x'] - tx) / tw
    ny = (point['y'] - ty) / th
    nx = max(0.0, min(1.0, nx))
    ny = max(0.0, min(1.0, ny))
    return {'x': nx, 'y': ny}


def _collect_relations(concept_hierarchy: Dict[str, Any]) -> List[Dict[str, Any]]:
    groups = concept_hierarchy.get("groups", [])
    relations = []
    for group in groups:
        relations.extend(group.get("relations", []))
    print("relation", relations)  
    return relations


def add_arrows(store: Dict[str, Any], concept_hierarchy: Dict[str, Any]) -> Dict[str, Any]:
    """根据概念层级关系生成箭头和绑定"""
    new_store_items: Dict[str, Any] = {}
    relations = _collect_relations(concept_hierarchy)
    print(f"Found {len(relations)} relations to process for arrows.")
    for rel in relations:
        source_ref = rel["source"]
        target_ref = rel["target"]

        # 这里的 source_ref / target_ref 是 relations 中的 node_id，
        # find_shape_id 会先用 concept_hierarchy 里的 node_id -> label，
        # 再用 label 在 store 里找到对应 shape。
        source_id = find_shape_id(store, source_ref, concept_hierarchy)
        target_id = find_shape_id(store, target_ref, concept_hierarchy)

        if not (source_id and target_id):
            print(f"Warning: Could not find shape IDs for relation: {source_ref} -> {target_ref}")
            continue

        source_shape = store[source_id]
        target_shape = store[target_id]

        start_edge, end_edge = _determine_edges(source_shape, target_shape)
        start_center = _get_edge_center(source_shape, start_edge)
        end_center = _get_edge_center(target_shape, end_edge)

        ax = min(start_center['x'], end_center['x'])
        ay = min(start_center['y'], end_center['y'])
        aw = end_center['x'] - start_center['x']
        ah = end_center['y'] - start_center['y']

        if aw == 0:
            aw = 1
        if ah == 0:
            ah = 1

        start_rel_x = start_center['x'] - ax
        start_rel_y = start_center['y'] - ay
        end_rel_x = end_center['x'] - ax
        end_rel_y = end_center['y'] - ay
        print(start_rel_x, start_rel_y, end_rel_x, end_rel_y)
        arrow_id = generate_tldraw_id("shape")
        new_store_items[arrow_id] = {
            "x": ax,
            "y": ay,
            "rotation": 0,
            "isLocked": False,
            "opacity": 1,
            "meta": {},
            "id": arrow_id,
            "type": "arrow",
            "parentId": store[source_id]["parentId"],
            "index": get_next_index("a1"),
            "typeName": "shape",
            "props": {
                "dash": "draw",
                "size": "m",
                "fill": "none",
                "color": "black",
                "labelColor": "black",
                "bend": 0,
                "start": {"x": start_rel_x, "y": start_rel_y},
                "end": {"x": end_rel_x, "y": end_rel_y},
                "arrowheadStart": "none",
                "arrowheadEnd": "arrow",
                "text": "",
                "labelPosition": 0.5,
                "font": "draw",
                "scale": 1
            }
        }

        binding_start_id = generate_tldraw_id('binding')
        new_store_items[binding_start_id] = {
            'meta': {},
            'id': binding_start_id,
            'type': 'arrow',
            'fromId': arrow_id,
            'toId': source_id,
            'props': {
                'isPrecise': True,
                'isExact': False,
                'normalizedAnchor': _make_normalized_anchor(start_center, source_shape),
                'terminal': 'start'
            },
            'typeName': 'binding'
        }

        binding_end_id = generate_tldraw_id('binding')
        new_store_items[binding_end_id] = {
            'meta': {},
            'id': binding_end_id,
            'type': 'arrow',
            'fromId': arrow_id,
            'toId': target_id,
            'props': {
                'isPrecise': True,
                'isExact': False,
                'normalizedAnchor': _make_normalized_anchor(end_center, target_shape),
                'terminal': 'end'
            },
            'typeName': 'binding'
        }

    return new_store_items


class ArrowToolInput(BaseModel):
    snapshot_json: Dict[str, Any] = Field(..., description="原始 snapshot.json 数据")
    concept_json: Dict[str, Any] = Field(..., description="concept_hierarchy.json 数据")
    output_path: Optional[str] = Field(None, description="可选：结果写入的 snapshot 文件路径")


def _arrow_tool_impl(
    snapshot_json: Dict[str, Any],
    concept_json: Dict[str, Any],
    output_path: Optional[str] = None,
) -> Dict[str, Any]:
    """LangChain 工具：根据概念关系为 snapshot 生成箭头并返回更新后的 JSON。"""
    snapshot = deepcopy(snapshot_json)
    store = snapshot.get("document", {}).get("store")
    if store is None:
        raise ValueError("snapshot_json 缺少 document.store 字段")

    new_items = add_arrows(store, concept_json)
    store.update(new_items)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)

    return snapshot

def make_arrow_adder_tool() -> StructuredTool:
    """创建箭头添加工具实例。"""
    return StructuredTool.from_function(
        func=_arrow_tool_impl,
        name="arrow_store_enricher",
        description="根据 concept_hierarchy 关系为 snapshot.json 添加 TLDraw 箭头元素",
        args_schema=ArrowToolInput,
    )
arrow_store_enricher = StructuredTool.from_function(
    func=_arrow_tool_impl,
    name="arrow_store_enricher",
    description="根据 concept_hierarchy 关系为 snapshot.json 添加 TLDraw 箭头元素",
    args_schema=ArrowToolInput,
)


def main():
    parser = argparse.ArgumentParser(description="为 snapshot.json 自动生成箭头元素")
    parser.add_argument(
        "--snapshot",
        type=str,
        default="snapshot.json",
        help="原始 snapshot.json 文件路径"
    )
    parser.add_argument(
        "--concept",
        type=str,
        default="concept_hierarchy.json",
        help="concept_hierarchy.json 文件路径"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="snapshot_with_arrows.json",
        help="结果输出路径"
    )

    args = parser.parse_args()

    with open(args.snapshot, "r", encoding="utf-8") as f:
        snapshot_json = json.load(f)
    with open(args.concept, "r", encoding="utf-8") as f:
        concept_json = json.load(f)

    result = arrow_store_enricher.invoke({
        "snapshot_json": snapshot_json,
        "concept_json": concept_json,
        "output_path": args.output,
    })

    print(
        f"Generated {len(result.get('document', {}).get('store', {}))} store items "
        f"and wrote output to {args.output}."
    )


if __name__ == "__main__":
    main()
