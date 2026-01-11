
from __future__ import annotations
import json
import os
import subprocess
from typing import Literal, Dict, List, Any, Optional
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

from langgraph.graph import StateGraph, END


# ========= Data structures =========
class TldrawDocument(TypedDict, total=False):
    # Minimal shape of a tldraw document as used here. We only need the
    # `document.store` mapping of shapes (keys like "shape:...")
    document: Dict[str, Any]
    session: Dict[str, Any]

class G6Graph(TypedDict):
    layout: Literal["dagre", "force", "circular"]
    nodes: List[Dict[str, Any]]          # [{"id": str, "label"?: str, "width"?: int, "height"?: int, "x"?: float, "y"?: float}, ...]
    edges: List[Dict[str, str]]          # [{"source": str, "target": str}, ...]

class AgentState(TypedDict):
    # now we accept a tldraw document as input
    tldraw_document: TldrawDocument
    g6_graph: G6Graph
    positions: Dict[str, List[float]]

from ..utils.layout_tools import make_layout_tool, make_rectpack_layout_tool





# `make_rectpack_layout_tool` has been moved to `layout_tools.py`.
# Use the factory imported at the top of the module (or the fallback stub).


# ---- New: wrap layout_snapshot_by_concept_hierarchy as a LangChain StructuredTool ----
class SnapshotLayoutInput(BaseModel):
    snapshot_path: str = Field(..., description="path to snapshot.json")
    concept_path: str = Field(..., description="path to concept_hierarchy.json")
    output_path: str = Field(default="snapshot_layouted.json", description="output snapshot path")
    node_path: str = Field(default="./g6_layout.js", description="path to g6_layout.js")
    rankdir: Optional[str] = Field(default="LR", description="rankdir for dagre layout (e.g. LR or TB)")
    nodesep: Optional[float] = Field(default=None, description="nodesep for dagre layout (pixels)")
    ranksep: Optional[float] = Field(default=None, description="ranksep for dagre layout (pixels)")
    padding_x: float = Field(default=40.0)
    padding_y: float = Field(default=40.0)
    inter_item_gap: float = Field(default=40.0)


def _snapshot_layout_tool_func(
    snapshot_path: str,
    concept_path: str,
    output_path: str = "snapshot_layouted.json",
    node_path: str = "./g6_layout.js",
    rankdir: Optional[str] = "LR",
    nodesep: Optional[float] = None,
    ranksep: Optional[float] = None,
    padding_x: float = 40.0,
    padding_y: float = 40.0,
    inter_item_gap: float = 40.0,
) -> str:
    """
    Wrap the existing script invocation as a tool by calling this module as a subprocess.
    Returns the path to the output snapshot (output_path) on success.
    """
    # Call the in-process function directly for better performance.
    layout_snapshot_by_concept_hierarchy(
        snapshot_path=snapshot_path,
        concept_path=concept_path,
        output_path=output_path,
        node_path=node_path,
        rankdir=rankdir or "LR",
        nodesep=nodesep,
        ranksep=ranksep,
        padding_x=padding_x,
        padding_y=padding_y,
        inter_item_gap=inter_item_gap,
    )
    return output_path


def make_snapshot_layout_tool() -> StructuredTool:
    """Create a StructuredTool that runs the snapshot layout pipeline.

    The tool executes the in-process layout function and returns the output path.
    """
    return StructuredTool.from_function(
        name="snapshot_layout",
        description=(
            "Layout a snapshot according to a concept_hierarchy and write the "
            "updated snapshot to the specified output path. Returns the output path."
        ),
        func=_snapshot_layout_tool_func,
        args_schema=SnapshotLayoutInput,
        return_direct=True,
    )


def layout_snapshot_by_concept_hierarchy(
    snapshot_path: str,
    concept_path: str,
    output_path: str = "snapshot_layouted.json",
    node_path: str = "./g6_layout.js",
    rankdir: str = "LR",
    nodesep: Optional[float] = None,
    ranksep: Optional[float] = None,
    padding_x: float = 40.0,
    padding_y: float = 40.0,
    inter_item_gap: float = 40.0,
) -> None:
    """
    Module-level function that lays out a snapshot according to a concept hierarchy
    and writes the updated snapshot to `output_path`.

    This function is the same logic that was previously in the module's
    __main__ block, extracted so it can be called directly.
    """
    with open(snapshot_path, 'r', encoding='utf-8') as f:
        snapshot = json.load(f)

    with open(concept_path, 'r', encoding='utf-8') as f:
        concept = json.load(f)

    store = (snapshot or {}).get("document", {}).get("store", {}) or {}

    # Pre-compute icon offsets relative to their corresponding geo shapes.
    # We assume icon ids follow the pattern "shape:<NodeId>_icon" and the
    # corresponding node id is "shape:<NodeId>", e.g. shape:N4_icon -> shape:N4.
    icon_offsets: Dict[str, Dict[str, float]] = {}

    def _build_icon_offsets() -> None:
        for key, shape in store.items():
            if not isinstance(shape, dict):
                continue
            if not key.startswith("shape:"):
                continue
            if shape.get("type") != "image":
                continue
            if not key.endswith("_icon"):
                continue
            base_id = key[len("shape:") : -len("_icon")]
            if not base_id:
                continue
            node_id = f"shape:{base_id}"
            node = store.get(node_id)
            if not isinstance(node, dict):
                continue
            try:
                node_x = float(node.get("x", 0))
                node_y = float(node.get("y", 0))
                icon_x = float(shape.get("x", 0))
                icon_y = float(shape.get("y", 0))
            except Exception:
                continue
            icon_offsets[node_id] = {
                "icon_id": key,
                "dx": icon_x - node_x,
                "dy": icon_y - node_y,
            }

    def _update_icon_position_for_node(node_id: str) -> None:
        """Update icon position so that it is left of the node and vertically centered.

        约定：node 是 geo 矩形，icon 是 image，命名为 shape:<NodeId>_icon。
        对齐规则：icon 放在矩形左侧，垂直方向居中，之间留固定水平间距。
        """
        info = icon_offsets.get(node_id)
        if not info:
            return
        icon_id = info.get("icon_id")
        if not icon_id:
            return

        node = store.get(node_id)
        icon = store.get(icon_id)
        if not isinstance(node, dict) or not isinstance(icon, dict):
            return

        node_props = (node.get("props", {}) or {})
        icon_props = (icon.get("props", {}) or {})
        try:
            node_x = float(node.get("x", 0))
            node_y = float(node.get("y", 0))
            node_w = float(node_props.get("w", 0))
            node_h = float(node_props.get("h", 0))
            icon_w = float(icon_props.get("w", 0))
            icon_h = float(icon_props.get("h", 0))
        except Exception:
            return

        # 水平内边距可以按需要调整，目前设为 12 像素
        margin = 12.0

        # 将 icon 放在矩形内部左侧，留出 margin 内边距，并垂直居中
        # node.x / node.y 是矩形左上角
        icon_x = node_x + margin
        icon_y = node_y + (node_h - icon_h) / 2.0

        icon["x"] = icon_x
        icon["y"] = icon_y

    _build_icon_offsets()

    # Build mapping from visible text to tldraw shape key (prefer geo shapes)
    text_to_shape = {}
    for key, shape in store.items():
        if not key.startswith("shape:"):
            continue
        if shape.get("type") != "geo":
            continue
        props = shape.get("props", {}) or {}
        text = props.get("text")
        if text:
            text = " ".join(str(text).split())
            text_to_shape.setdefault(text, key)
    print("text_to_shape mapping:", text_to_shape)
    # Helper: find group object by id
    groups_by_id = {g.get("id"): g for g in (concept.get("groups") or [])}

    root_id = concept.get("root_group")
    if not root_id or root_id not in groups_by_id:
        raise RuntimeError("root_group not found in concept_hierarchy")

    root_group = groups_by_id[root_id]

    # Top-level big groups are the members of the root group (they reference group ids)
    big_group_refs = [m.get("ref") for m in (root_group.get("members") or []) if m.get("kind") == "group"]
    def _build_group_info(bgid: str, groups_by_id: Dict[str, Any], text_to_shape: Dict[str, str], store: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Build and return a single big_group dict for the given group id.

        Returns None when the group id is missing or has no valid members.
        """
        g = groups_by_id.get(bgid)
        if not g:
            return None
        group_label = g.get("label")
        
        frame_shape_key = None
        if group_label:
            frame_shape_key = text_to_shape.get(str(group_label).strip())
        members: List[tuple] = []
        for m in (g.get("members") or []):
            if m.get("kind") == "node":
                print("node member:", m)
                label = m.get("label") or (m.get("node") or {}).get("label")
                if not label:
                    continue
                shape_key = text_to_shape.get(str(label).strip())
                if shape_key:
                    members.append((label, shape_key))

        if not members:
            # keep same behavior as before (skip groups without members)
            return {"group_id": bgid, "group_label": group_label, "frame_shape_key": frame_shape_key, "members": []}

        return {
            "group_id": bgid,
            "group_label": group_label,
            "frame_shape_key": frame_shape_key,
            "members": members,
        }

    big_groups: List[Dict[str, Any]] = []
    for bgid in big_group_refs:
        info = _build_group_info(bgid, groups_by_id, text_to_shape, store)
        if not info:
            continue
        big_groups.append(info)

    # 1) For each big group, perform a vertical layout of its member items
    layout_tool = make_layout_tool()
    for bg in big_groups:
        members = bg["members"]
        if not members:
            continue

        # Create a temporary tldraw document containing only the group's members
        tmp_doc = {"document": {"store": {}}, "session": {}}
        tmp_store = tmp_doc["document"]["store"]
        for (label, key) in members:
            s = store.get(key)
            if not s:
                continue
            props = s.get("props", {}) or {}
            top_x = float(s.get("x", 0))
            top_y = float(s.get("y", 0))
            w = float(props.get("w", 100))
            h = float(props.get("h", 40))
            tmp_store[key] = {
                "x": top_x + w / 2.0,
                "y": top_y + h / 2.0,
                "id": key,
                "type": "geo",
                "props": {"w": w, "h": h, "text": props.get("text")},
                "parentId": "page:page",
                "typeName": "shape",
            }

        # Compute positions for members using the layout tool (fallback to simple stacking)
        member_positions = {}
        try:
            member_positions = layout_tool.func(
                tldraw_document=tmp_doc,
                node_path=node_path,
                rankdir="LR",
                nodesep=nodesep,
                ranksep=ranksep,
            )
        except FileNotFoundError:
            # If the Node layout script is not available, fall back to stacked layout
            keys = list(tmp_store.keys())
            keys.sort(key=lambda k: float(tmp_store[k].get("y", 0)))
            y = 0.0
            for k in keys:
                w = float(tmp_store[k]["props"].get("w", 100))
                h = float(tmp_store[k]["props"].get("h", 40))
                member_positions[k] = [0.0, y + h / 2.0]
                y += h + inter_item_gap

        positioned = []
        for (label, key) in members:
            s = store.get(key)
            if not s:
                continue
            props = s.get("props", {}) or {}
            w = float(props.get("w", 100))
            h = float(props.get("h", 40))
            pos = member_positions.get(key)
            if not pos:
                px = float(s.get("x", 0)) + w / 2.0
                py = float(s.get("y", 0)) + h / 2.0
            else:
                px = float(pos[0])
                py = float(pos[1])
            positioned.append((label, key, w, h, px, py))

        if not positioned:
            continue

        positioned.sort(key=lambda t: t[4])

        # Compute vertical gaps between positioned items (at least inter_item_gap)
        gaps = []
        for i in range(len(positioned) - 1):
            _, _, w1, h1, x1, y1 = positioned[i]
            _, _, w2, h2, x2, y2 = positioned[i + 1]
            raw_gap = (y2 - y1) - (h1 + h2) / 2.0
            gaps.append(max(inter_item_gap, raw_gap))

        total_h = sum(p[3] for p in positioned)
        inner_h = total_h + sum(gaps) if gaps else total_h

        inner_w = max(p[2] for p in positioned)
        new_frame_w = inner_w + 2 * padding_x
        new_frame_h = inner_h + 2 * padding_y
        frame_key = bg.get("frame_shape_key")
        if frame_key and frame_key in store:
            frame = store[frame_key]
            frame_props = frame.get("props", {}) or {}
            try:
                orig_w = float(frame_props.get("w", 0))
            except Exception:
                orig_w = 0.0
            final_w = new_frame_w
            if orig_w and orig_w > final_w:
                final_w = orig_w
            frame_props["w"] = final_w
            frame_props["h"] = new_frame_h
            frame["props"] = frame_props
            frame_x = float(frame.get("x", 0))
            frame_y = float(frame.get("y", 0))
        else:
            frame_x = 0.0
            frame_y = 0.0
            fid = f"shape:group_frame_{bg['group_id']}"
            store[fid] = {
                "x": frame_x,
                "y": frame_y,
                "id": fid,
                "type": "geo",
                "props": {"w": new_frame_w, "h": new_frame_h, "text": bg.get("group_label") or bg['group_id']},
                "parentId": "page:page",
                "typeName": "shape",
            }
            bg["frame_shape_key"] = fid

        py_min = positioned[0][5] if positioned else 0.0
        bg["_positioned_members"] = [(p[1], p[2], p[3], p[5]) for p in positioned]
        bg["_py_min"] = py_min
        bg["_gaps"] = gaps
        bg["_frame_w"] = new_frame_w
        bg["_frame_h"] = new_frame_h

    # 2) Unify frame sizes and build a temporary document for horizontal layout
    max_w = 0.0
    max_h = 0.0
    for bg in big_groups:
        fw = bg.get("_frame_w") or 0.0
        fh = bg.get("_frame_h") or 0.0
        if fw and fw > max_w:
            max_w = fw
        if fh and fh > max_h:
            max_h = fh
    if not max_w:
        max_w = 200.0
    if not max_h:
        max_h = 200.0
    tmp_doc = {"document": {"store": {}}, "session": {}}
    tmp_store = tmp_doc["document"]["store"]
    for bg in big_groups:
        fk = bg.get("frame_shape_key")
        if not fk or fk not in store:
            continue
        fs = store[fk]
        node_id = f"shape:layout_{bg['group_id']}"
        top_x = float(fs.get("x", 0))
        top_y = float(fs.get("y", 0))
        # Use per-frame computed width/height when available instead of
        # the unified max_w/max_h so frames keep their calculated sizes.
        per_w = float((fs.get("props", {}) or {}).get("w") or bg.get("_frame_w") or max_w)
        per_h = float((fs.get("props", {}) or {}).get("h") or bg.get("_frame_h") or max_h)

        # 如果某个 group 的高度大于最大高度的 2/3，则将该 group 的高度设为 max_h
        try:
            if max_h and per_h > (2.0 / 3.0) * float(max_h):
                per_h = float(max_h)
        except Exception:
            # 保持容错：如果比较失败，保留原始 per_h
            pass

        # 将这里计算得到的 per_w/per_h 同步回原始 store 中对应的 frame props，
        # 以便后续基于 store 的 frame_entries 和最终写出的 snapshot 使用到更新后的尺寸。
        try:
            fs_props = (fs.get("props", {}) or {})
            fs_props["w"] = per_w
            fs_props["h"] = per_h
            fs["props"] = fs_props
        except Exception:
            pass

        tmp_store[node_id] = {
            "x": top_x + per_w / 2.0,
            "y": top_y + per_h / 2.0,
            "id": node_id,
            "type": "geo",
            "props": {"w": per_w, "h": per_h, "text": bg.get("group_label") or bg['group_id']},
            "parentId": "page:page",
            "typeName": "shape",
        }

    positions = {}
    try:
        layout_tool = make_rectpack_layout_tool()
        positions = layout_tool.func(
            tldraw_document=tmp_doc,
        )
    except FileNotFoundError:
        # Fallback: place frames horizontally with fixed spacing
        tmp_keys = list(tmp_store.keys())
        if tmp_keys:
            total_w = sum(float(tmp_store[k]["props"]["w"]) for k in tmp_keys)
            spacing = 80.0
            x = 200.0
            for k in tmp_keys:
                w = float(tmp_store[k]["props"]["w"])
                positions[k] = [x + w / 2.0, 500.0]
                x += w + spacing

    frame_entries = []
    for bg in big_groups:
        node_key = f"shape:layout_{bg['group_id']}"
        pos = positions.get(node_key)
        fk = bg.get("frame_shape_key")
        if not fk or fk not in store:
            continue
        frame = store[fk]
        props = frame.get("props", {}) or {}
        cur_w = float(props.get("w", 200))
        cur_h = float(props.get("h", 200))
        frame_entries.append((bg, fk, node_key, cur_w, cur_h))

    if frame_entries:
        max_w = max(e[3] for e in frame_entries)
        max_h = max(e[4] for e in frame_entries)
    else:
        max_w = max_h = 200.0

    for (bg, fk, node_key, w, h) in frame_entries:
        frame = store[fk]
        props = frame.get("props", {}) or {}
        # Use each entry's computed w/h rather than forcing max_w/max_h
        props["w"] = float(w)
        props["h"] = float(h)
        frame["props"] = props

        frame_left = float(frame.get("x", 0))
        frame_top = float(frame.get("y", 0))
        p = positions.get(node_key)
        if p:
            new_left = float(p[0]) - w / 2.0
            new_top = float(p[1]) - h / 2.0
            frame["x"] = new_left
            frame["y"] = new_top
            frame_left = new_left
            frame_top = new_top

        center_x = frame_left + w / 2.0
        top_edge = frame_top

        positioned_members = bg.get("_positioned_members")
        py_min = bg.get("_py_min")
        if positioned_members and py_min is not None:
            first_key, first_w, first_h, first_orig_py = positioned_members[0]
            target_first_center = top_edge + padding_y + first_h / 2.0
            delta = target_first_center - float(first_orig_py)
            for (key, item_w, item_h, orig_py) in positioned_members:
                s = store.get(key)
                if not s:
                    continue
                new_center = float(orig_py) + delta
                s["y"] = new_center - item_h / 2.0 + 10
                s["x"] = center_x - item_w / 2.0
                _update_icon_position_for_node(key)
        else:
            cur_y = top_edge + padding_y
            members = bg.get("members") or []
            for (label, key) in members:
                s = store.get(key)
                if not s:
                    continue
                props_s = s.get("props", {}) or {}
                item_h = float(props_s.get("h", 40))
                s["y"] = cur_y
                s["x"] = center_x - float(props_s.get("w", 100)) / 2.0
                _update_icon_position_for_node(key)
                cur_y += item_h + inter_item_gap

    # Center alignment adjustment (preserve existing behavior)
    title_key = "shape:G_AI"
    title = store.get(title_key)
    if title and frame_entries:
        try:
            title_props = title.get("props", {}) or {}
            title_w = float(title_props.get("w", 0))
            title_h = float(title_props.get("h", 0))
            title_x = float(title.get("x", 0))
            title_y = float(title.get("y", 0))
            title_center_x = title_x + title_w / 2.0
            title_bottom = title_y + title_h

            centers = []
            for idx, (bg, fk, node_key, _, _) in enumerate(frame_entries):
                f = store.get(fk)
                if not f:
                    continue
                f_props = f.get("props", {}) or {}
                fw = float(f_props.get("w", max_w))
                fx = float(f.get("x", 0))
                center_x = fx + fw / 2.0
                centers.append((center_x, idx))

            if centers:
                centers.sort(key=lambda t: t[0])
                n_centers = len(centers)
                apply_shift = True
                if n_centers % 2 == 1:
                    mid_idx = centers[n_centers // 2][1]
                    mid_bg, mid_fk, _, _, _ = frame_entries[mid_idx]
                    mid_frame = store.get(mid_fk)
                    if not mid_frame:
                        apply_shift = False
                    mid_props = mid_frame.get("props", {}) or {}
                    mid_fw = float(mid_props.get("w", max_w))
                    mid_cx = float(mid_frame.get("x", 0)) + mid_fw / 2.0
                    current_top = float(mid_frame.get("y", 0))
                else:
                    left_idx = centers[n_centers // 2 - 1][1]
                    right_idx = centers[n_centers // 2][1]
                    left_fk = frame_entries[left_idx][1]
                    right_fk = frame_entries[right_idx][1]
                    left_f = store.get(left_fk)
                    right_f = store.get(right_fk)
                    if not left_f or not right_f:
                        apply_shift = False
                    left_props = left_f.get("props", {}) or {}
                    right_props = right_f.get("props", {}) or {}
                    lw = float(left_props.get("w", max_w))
                    rw = float(right_props.get("w", max_w))
                    left_cx = float(left_f.get("x", 0)) + lw / 2.0
                    right_cx = float(right_f.get("x", 0)) + rw / 2.0
                    mid_cx = (left_cx + right_cx) / 2.0
                    current_top = (float(left_f.get("y", 0)) + float(right_f.get("y", 0))) / 2.0

                desired_top = title_bottom + padding_y
                delta_x = title_center_x - mid_cx
                delta_y = desired_top - current_top

                if apply_shift:
                    for (bg, fk, node_key, _, _) in frame_entries:
                        f = store.get(fk)
                        if not f:
                            continue
                        f["x"] = float(f.get("x", 0)) + delta_x
                        f["y"] = float(f.get("y", 0)) + delta_y

                        # Shift member items together with the frame
                        positioned_members = bg.get("_positioned_members")
                        if positioned_members:
                            for (key, item_w, item_h, orig_py) in positioned_members:
                                s = store.get(key)
                                if not s:
                                    continue
                                s["x"] = float(s.get("x", 0)) + delta_x
                                s["y"] = float(s.get("y", 0)) + delta_y
                                _update_icon_position_for_node(key)
                        else:
                            for (label, key) in bg.get("members") or []:
                                s = store.get(key)
                                if not s:
                                    continue
                                s["x"] = float(s.get("x", 0)) + delta_x
                                s["y"] = float(s.get("y", 0)) + delta_y
                                _update_icon_position_for_node(key)
        except Exception:
            pass

        try:
            min_x = None
            for s in store.values():
                try:
                    if "x" in s:
                        xval = float(s.get("x", 0))
                    else:
                        continue
                except Exception:
                    continue
                if min_x is None or xval < min_x:
                    min_x = xval

            if min_x is not None and min_x < 500:
                shift_x = 500.0 - min_x
                for key, s in store.items():
                    try:
                        if "x" in s:
                            s["x"] = float(s.get("x", 0)) + shift_x
                    except Exception:
                        pass

                # After global shift, re-sync all icons based on updated node positions.
                for node_id in list(icon_offsets.keys()):
                    _update_icon_position_for_node(node_id)
        except Exception:
            pass

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    return snapshot



if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", default="./tmp_snapshot.json", help="path to snapshot.json")
    parser.add_argument("--concept", default="./concept_hierarchy.json", help="path to concept_hierarchy.json")
    parser.add_argument("--output", default="./snapshot_layouted.json", help="output snapshot path")
    parser.add_argument("--node_path", default="./g6_layout.js", help="path to g6_layout.js")
    parser.add_argument("--rankdir", default="LR", help="rankdir for dagre layout (e.g. LR or TB)")
    parser.add_argument("--nodesep", default=50, type=float, help="nodesep for dagre layout (pixels)")
    parser.add_argument("--ranksep", default=50, type=float, help="ranksep for dagre layout (pixels)")
    args = parser.parse_args()

    layout_snapshot_by_concept_hierarchy(
        snapshot_path=args.snapshot,
        concept_path=args.concept,
        output_path=args.output,
        node_path=args.node_path,
        rankdir=args.rankdir,
        nodesep=args.nodesep,
        ranksep=args.ranksep,
    )
