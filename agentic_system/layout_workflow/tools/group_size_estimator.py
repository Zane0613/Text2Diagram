from __future__ import annotations

import json
from copy import deepcopy
from math import ceil, sqrt
from typing import Any, Dict, List, Tuple

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field


class GroupSizeEstimatorInput(BaseModel):
    group: Dict[str, Any] | None = Field(
        default=None, description="Single group object (backward compatible)."
    )
    groups: List[Dict[str, Any]] | None = Field(
        default=None, description="List of group objects to size (preferred when multiple groups present)."
    )
    default_arrangement: str = Field(default="vertical", description="Fallback layout arrangement.")
    default_padding: float = Field(default=0.0, description="Fallback padding (pixels) applied on each side.")
    default_margin: float = Field(default=0.0, description="Fallback gap between members (pixels).")
    default_alignment: str = Field(default="start", description="Fallback alignment flag (non-sizing hint).")


class _Defaults:
    def __init__(self, arrangement: str, padding: float, margin: float, alignment: str):
        self.arrangement = arrangement
        self.padding = padding
        self.margin = margin
        self.alignment = alignment


def _safe_float(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(fallback)


def _padding_totals(padding: Any, default_padding: float) -> Tuple[float, float]:
    base = _safe_float(default_padding, 0.0)
    if isinstance(padding, (int, float)):
        val = float(padding)
        return val * 2.0, val * 2.0
    if isinstance(padding, dict):
        left = padding.get("left")
        right = padding.get("right")
        top = padding.get("top")
        bottom = padding.get("bottom")
        horizontal = padding.get("x") if padding.get("x") is not None else padding.get("horizontal")
        vertical = padding.get("y") if padding.get("y") is not None else padding.get("vertical")
        total_x = (
            _safe_float(left, base)
            + _safe_float(right, base)
            if left is not None or right is not None
            else _safe_float(horizontal, base) * 2.0
        )
        total_y = (
            _safe_float(top, base)
            + _safe_float(bottom, base)
            if top is not None or bottom is not None
            else _safe_float(vertical, base) * 2.0
        )
        return total_x, total_y
    return base * 2.0, base * 2.0


def _gap_values(margin: Any, default_margin: float) -> Tuple[float, float]:
    base = _safe_float(default_margin, 0.0)
    if isinstance(margin, (int, float)):
        val = float(margin)
        return val, val
    if isinstance(margin, dict):
        x_gap = margin.get("x") if margin.get("x") is not None else margin.get("horizontal")
        y_gap = margin.get("y") if margin.get("y") is not None else margin.get("vertical")
        return _safe_float(x_gap, base), _safe_float(y_gap, base)
    return base, base


def _read_member_min_size(member: Dict[str, Any]) -> Tuple[float, float]:
    style = (member or {}).get("style") or {}
    target = style.get("background") or style
    w = _safe_float(target.get("min_width") or target.get("w") or target.get("width"), 0.0)
    h = _safe_float(target.get("min_height") or target.get("h") or target.get("height"), 0.0)
    return w, h


def _compute_grid(child_sizes: List[Tuple[str, float, float]], cols_hint: int, margin_x: float, margin_y: float) -> Tuple[float, float]:
    if not child_sizes:
        return 0.0, 0.0
    n = len(child_sizes)
    cols = max(1, cols_hint or int(ceil(sqrt(n))))
    rows = int(ceil(n / cols))

    col_widths = [0.0 for _ in range(cols)]
    row_heights = [0.0 for _ in range(rows)]

    for idx, (_, w, h) in enumerate(child_sizes):
        r = idx // cols
        c = idx % cols
        col_widths[c] = max(col_widths[c], w)
        row_heights[r] = max(row_heights[r], h)

    total_w = sum(col_widths) + margin_x * (cols - 1 if cols > 1 else 0)
    total_h = sum(row_heights) + margin_y * (rows - 1 if rows > 1 else 0)
    return total_w, total_h


def _compute_group_size(
    group: Dict[str, Any],
    defaults: _Defaults,
    path: str,
    size_map: Dict[str, Dict[str, float]],
) -> Tuple[float, float, Dict[str, Any]]:
    """Compute a single group's size (non-nested members)."""
    updated_group = deepcopy(group)
    design_props = (updated_group.get("design_props") or {}) if isinstance(updated_group, dict) else {}

    padding_raw = design_props.get("member_layout_padding", defaults.padding)
    margin_raw = design_props.get("member_layout_margin", defaults.margin)
    arrangement_raw = design_props.get("member_layout_arrangement", defaults.arrangement)
    alignment_raw = design_props.get("member_layout_alignment", defaults.alignment)

    pad_x_total, pad_y_total = _padding_totals(padding_raw, defaults.padding)
    margin_x, margin_y = _gap_values(margin_raw, defaults.margin)

    arrangement = str(arrangement_raw or defaults.arrangement).lower()
    alignment = str(alignment_raw or defaults.alignment).lower()

    members = updated_group.get("members") or {}
    child_sizes: List[Tuple[str, float, float]] = []

    for name, member in members.items():
        if isinstance(member, dict):
            # No deeper nesting; treat any group member as a leaf by its own style/background.
            w, h = _read_member_min_size(member)
            child_sizes.append((name, w, h))
        else:
            child_sizes.append((name, 0.0, 0.0))

    if arrangement in {"horizontal", "row", "hstack"}:
        total_w = sum(w for _, w, _ in child_sizes)
        total_w += margin_x * (len(child_sizes) - 1 if len(child_sizes) > 1 else 0)
        total_h = max((h for _, _, h in child_sizes), default=0.0)
    elif arrangement in {"vertical", "column", "vstack"}:
        total_w = max((w for _, w, _ in child_sizes), default=0.0)
        total_h = sum(h for _, _, h in child_sizes)
        total_h += margin_y * (len(child_sizes) - 1 if len(child_sizes) > 1 else 0)
    else:
        cols_hint = _safe_float(design_props.get("member_layout_columns"), 0)
        grid_w, grid_h = _compute_grid(child_sizes, int(cols_hint), margin_x, margin_y)
        total_w = grid_w
        total_h = grid_h

    body_w = total_w + pad_x_total
    body_h = total_h + pad_y_total

    style = updated_group.get("style") or {}
    background = style.get("background") or {}
    title = style.get("title") or {}

    min_bg_w = _safe_float(background.get("min_width") or background.get("w") or background.get("width"), 0.0)
    min_bg_h = _safe_float(background.get("min_height") or background.get("h") or background.get("height"), 0.0)
    title_w = _safe_float(title.get("min_width") or title.get("w") or title.get("width"), 0.0)
    title_h = _safe_float(title.get("min_height") or title.get("h") or title.get("height"), 0.0)

    final_w = max(body_w, title_w, min_bg_w)
    final_h = max(body_h + title_h, min_bg_h)

    background["computed_width"] = final_w
    background["computed_height"] = final_h
    style["background"] = background
    if title:
        style["title"] = title
    updated_group["style"] = style

    size_map[path or "root"] = {
        "width": final_w,
        "height": final_h,
        "arrangement": arrangement,
        "child_count": len(child_sizes),
        "alignment": alignment,
    }

    return final_w, final_h, updated_group


def _group_size_estimator_tool(
    group: Dict[str, Any] | None = None,
    groups: List[Dict[str, Any]] | None = None,
    default_arrangement: str = "vertical",
    default_padding: float = 0.0,
    default_margin: float = 0.0,
    default_alignment: str = "start",
) -> Dict[str, Any]:
    defaults = _Defaults(
        arrangement=default_arrangement,
        padding=default_padding,
        margin=default_margin,
        alignment=default_alignment,
    )

    if groups is not None:
        results = []
        combined_size_map: Dict[str, Dict[str, float]] = {}
        for idx, g in enumerate(groups):
            size_map: Dict[str, Dict[str, float]] = {}
            width, height, updated_group = _compute_group_size(g, defaults, path=f"group_{idx}", size_map=size_map)
            combined_size_map.update(size_map)
            results.append({"width": width, "height": height, "group": updated_group})
        return {"groups": results, "size_map": combined_size_map}

    if group is None:
        raise ValueError("Either `group` or `groups` must be provided.")

    size_map: Dict[str, Dict[str, float]] = {}
    width, height, updated_group = _compute_group_size(group, defaults, path="root", size_map=size_map)
    return {
        "width": width,
        "height": height,
        "group": updated_group,
        "size_map": size_map,
    }


group_size_estimator = StructuredTool.from_function(
    func=_group_size_estimator_tool,
    name="group_size_estimator",
    description=(
        "Estimate the minimal background width and height for a group so it encloses its members. "
        "Respects member_layout_padding, member_layout_margin, member_layout_arrangement, and title sizes. "
        "Returns the updated group with background.computed_width/background.computed_height and a size_map."
    ),
    args_schema=GroupSizeEstimatorInput,
)


if __name__ == "__main__":
    sample_groups = [
        {
            "type": "group",
            "style": {
                "title": {"min_width": 10, "min_height": 10},
                "background": {"min_width": 100, "min_height": 100},
            },
            "members": {
                "NodeA": {"type": "leaf", "style": {"min_width": 10, "min_height": 10}},
                "NodeB": {
                    "type": "group",
                    "style": {
                        "title": {"min_width": 10, "min_height": 10},
                        "background": {"min_width": 100, "min_height": 100},
                    },
                    "design_props": {},
                },
            },
            "design_props": {
                "member_layout_padding": 20,
                "member_layout_margin": 12,
                "member_layout_arrangement": "vertical",
                "member_layout_alignment": "start",
            },
        },
        {
            "type": "group",
            "style": {
                "title": {"min_width": 8, "min_height": 8},
                "background": {"min_width": 80, "min_height": 80},
            },
            "members": {
                "NodeC": {"type": "leaf", "style": {"min_width": 30, "min_height": 12}},
            },
            "design_props": {
                "member_layout_padding": 10,
                "member_layout_margin": 6,
                "member_layout_arrangement": "horizontal",
                "member_layout_alignment": "center",
            },
        },
    ]

    result = group_size_estimator.invoke({"groups": sample_groups})
    print(json.dumps(result, indent=2))
