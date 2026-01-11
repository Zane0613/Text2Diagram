"""Factory functions for StructuredTool wrappers moved out of position_tool.py

These functions are implemented to avoid circular import problems by
performing a lazy import of the actual layout functions and Pydantic
schemas from `position_tool` when the factory is called.

This module exposes:
- make_layout_tool()
- make_rectpack_layout_tool()

Both functions return a LangChain StructuredTool created with
StructuredTool.from_function(...).
"""
from __future__ import annotations
import json
import os
import subprocess
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

# Optional import for rectpack-based fallback layout (keep local to this module)
try:
    from rectpack import newPacker
except Exception:
    newPacker = None


class LayoutToolInput(BaseModel):
    tldraw_document: Dict[str, Any] = Field(..., description="tldraw JSON document (full document).")
    node_path: Optional[str] = Field(default="./g6_layout.js", description="Path to g6_layout.js")
    rankdir: Optional[str] = Field(default=None, description="Optional dagre rank direction (e.g. 'TB' or 'LR'). If provided, passed to g6_layout.js.")
    nodesep: Optional[float] = Field(default=None, description="Optional dagre nodesep (pixels). If provided, passed to g6_layout.js.")
    ranksep: Optional[float] = Field(default=None, description="Optional dagre ranksep (pixels). If provided, passed to g6_layout.js.")
    drop_virtual_hyperedge_nodes: bool = Field(default=True, description="If true, remove __he__:* nodes from the output positions.")


def _layout_tool_fn(
    tldraw_document: Dict[str, Any],
    node_path: str = "./g6_layout.js",
    rankdir: Optional[str] = None,
    nodesep: Optional[float] = None,
    ranksep: Optional[float] = None,
    drop_virtual_hyperedge_nodes: bool = True,
) -> Dict[str, List[float]]:
    """Wrapper that delegates to the graph helpers defined in position_tool.

    To avoid circular imports at module import time, import the required
    helper functions lazily inside this function.
    """
    # Use local helpers implemented in this module (no imports from position_tool)
    g6 = _tldraw_to_g6(tldraw_document)
    if rankdir:
        g6 = dict(g6)
        g6["rankdir"] = rankdir
    if nodesep is not None:
        g6 = dict(g6)
        try:
            g6["nodesep"] = float(nodesep)
        except Exception:
            pass
    if ranksep is not None:
        g6 = dict(g6)
        try:
            g6["ranksep"] = float(ranksep)
        except Exception:
            pass

    positions = _run_g6_layout(g6, node_path=node_path)
    return positions


def _tldraw_to_g6(tldraw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a minimal tldraw document into a G6-like graph dict.

    This mirrors the previous implementation but keeps types generic so
    `layout_tools` is self-contained and does not import from position_tool.
    """
    store = (tldraw or {}).get("document", {}).get("store", {}) or {}

    geo_nodes: List[Dict[str, Any]] = []
    arrows: List[Dict[str, Any]] = []

    for key, shape in store.items():
        if not str(key).startswith("shape:"):
            continue
        typ = shape.get("type")
        if typ == "geo":
            sid = str(shape.get("id"))
            props = shape.get("props", {}) or {}
            top_x = float(shape.get("x", 0))
            top_y = float(shape.get("y", 0))
            w = float(props.get("w", 100))
            h = float(props.get("h", 40))
            center_x = top_x + w / 2.0
            center_y = top_y + h / 2.0
            label = props.get("text") or sid
            geo_nodes.append({"id": sid, "label": label, "width": w, "height": h, "x": center_x, "y": center_y})
        elif typ == "arrow":
            sid = str(shape.get("id"))
            props = shape.get("props", {}) or {}
            base_x = float(shape.get("x", 0))
            base_y = float(shape.get("y", 0))
            start = props.get("start", {}) or {}
            end = props.get("end", {}) or {}
            start_abs = (base_x + float(start.get("x", 0)), base_y + float(start.get("y", 0)))
            end_abs = (base_x + float(end.get("x", 0)), base_y + float(end.get("y", 0)))
            arrows.append({"id": sid, "start": start_abs, "end": end_abs})

    g6_nodes: List[Dict[str, Any]] = []
    node_centers: Dict[str, tuple] = {}
    for n in geo_nodes:
        g6_nodes.append({"id": n["id"], "label": n.get("label", n["id"]), "width": n.get("width", 100), "height": n.get("height", 40), "x": n.get("x"), "y": n.get("y")})
        node_centers[n["id"]] = (float(n.get("x", 0)), float(n.get("y", 0)))

    def _dist(a, b):
        return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

    g6_edges: List[Dict[str, str]] = []
    MAX_MATCH_DIST = 200.0
    for a in arrows:
        start_pt = a["start"]
        end_pt = a["end"]
        start_candidate = None
        end_candidate = None
        start_min = float("inf")
        end_min = float("inf")
        for nid, center in node_centers.items():
            d1 = _dist(start_pt, center)
            d2 = _dist(end_pt, center)
            if d1 < start_min:
                start_min = d1
                start_candidate = nid
            if d2 < end_min:
                end_min = d2
                end_candidate = nid

        if start_candidate and end_candidate and start_candidate != end_candidate and start_min <= MAX_MATCH_DIST and end_min <= MAX_MATCH_DIST:
            g6_edges.append({"source": start_candidate, "target": end_candidate})

    layout = "dagre"
    return {"layout": layout, "nodes": g6_nodes, "edges": g6_edges}


def _run_g6_layout(g6: Dict[str, Any], node_path: str) -> Dict[str, List[float]]:
    """
    Call the node script `g6_layout.js` and return positions mapping.
    """
    if not os.path.exists(node_path):
        raise FileNotFoundError(f"g6_layout.js not found at: {node_path}")

    proc = subprocess.Popen([
        "node", node_path
    ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    payload = json.dumps(g6)
    out, err = proc.communicate(input=payload, timeout=120)

    if proc.returncode != 0:
        raise RuntimeError(f"g6_layout.js failed (code {proc.returncode}): {err.strip()}")

    data = json.loads(out or "{}")
    positions = data.get("positions") or {}
    return {k: [float(v[0]), float(v[1])] for k, v in positions.items()}


class RectpackLayoutInput(BaseModel):
    tldraw_document: Dict[str, Any] = Field(..., description="tldraw JSON document (full document).")
    margin: float = Field(default=10.0, description="Total margin (pixels) to add to each rect when packing.")
    bin_width: Optional[float] = Field(default=None, description="Optional explicit bin width for packing.")
    bin_height: Optional[float] = Field(default=None, description="Optional explicit bin height for packing.")


def _rectpack_layout_fn(
    tldraw_document: Dict[str, Any],
    margin: float = 40.0,
    bin_width: Optional[float] = None,
    bin_height: Optional[float] = None,
) -> Dict[str, List[float]]:
    """Layout tldraw geo shapes using rectpack with an inflation margin.

    Implementation is adapted from the previous module location. This
    function does not import position_tool helpers and runs independently.
    """
    if newPacker is None:
        raise RuntimeError("rectpack is required for rectpack_layout but is not installed. Install via: pip install rectpack")

    store = (tldraw_document or {}).get("document", {}).get("store", {}) or {}

    # collect geo shapes
    nodes: List[Dict[str, Any]] = []
    for key, shape in store.items():
        if not str(key).startswith("shape:"):
            continue
        if shape.get("type") != "geo":
            continue
        props = shape.get("props", {}) or {}
        top_x = float(shape.get("x", 0))
        top_y = float(shape.get("y", 0))
        w = float(props.get("w", 100))
        h = float(props.get("h", 40))
        nodes.append({"id": key, "w": w, "h": h, "orig_center_x": top_x + w / 2.0, "orig_center_y": top_y + h / 2.0})

    if not nodes:
        return {}
    # inflated sizes
    inflated = []
    for n in nodes:
        iw = float(n["w"]) + float(margin)
        ih = float(n["h"]) + float(margin)
        inflated.append((n["id"], iw, ih))
    # default bin sizes
    default_bin_w = sum(iw for (_, iw, _) in inflated)
    default_bin_h = max(ih for (_, _, ih) in inflated)
    bw = float(bin_width) if (bin_width is not None) else default_bin_w
    bh = float(bin_height) if (bin_height is not None) else default_bin_h
    # Setup packer
    packer = newPacker(rotation=False)
    packer.add_bin(int(max(1, round(bw))), int(max(1, round(bh))))
    id_to_orig = {n["id"]: (n["w"], n["h"]) for n in nodes}
    for (rid, iw, ih) in inflated:
        packer.add_rect(int(max(1, round(iw))), int(max(1, round(ih))), rid)

    packer.pack()
    positions: Dict[str, List[float]] = {}
    print("Packer rects:", list(packer.rect_list()))
    for item in packer.rect_list():
        try:
            if len(item) == 5:
                x, y, pw, ph, rid = item
            elif len(item) == 6:
                _bin, x, y, pw, ph, rid = item
            else:
                rid = None
                nums = []
                for it in item:
                    if isinstance(it, str):
                        rid = it
                    elif isinstance(it, (int, float)):
                        nums.append(float(it))
                if rid is None or len(nums) < 4:
                    continue
                x, y, pw, ph = nums[:4]

            orig_w, orig_h = id_to_orig.get(rid, (pw - margin, ph - margin))
            center_x = float(x) + float(orig_w) / 2.0
            center_y = float(y) + float(orig_h) / 2.0
            positions[rid] = [center_x, center_y]
        except Exception:
            continue

    return positions


def make_layout_tool() -> StructuredTool:
    return StructuredTool.from_function(
        name="hypergraph_layout",
        description=(
            "Convert a tldraw document into AntV G6 graph position, "
            "call g6_layout.js to compute coordinates, and return {node_id: [x,y]}."
        ),
        func=_layout_tool_fn,
        args_schema=LayoutToolInput,
        return_direct=True,
    )


def make_rectpack_layout_tool() -> StructuredTool:
    return StructuredTool.from_function(
        name="rectpack_layout",
        description=(
            "Layout a tldraw document using rectpack. Each rect is inflated by `margin` before packing, "
            "so returned centers should be used with the original sizes to produce `margin` pixels between items."
        ),
        func=_rectpack_layout_fn,
        args_schema=RectpackLayoutInput,
        return_direct=True,
    )
