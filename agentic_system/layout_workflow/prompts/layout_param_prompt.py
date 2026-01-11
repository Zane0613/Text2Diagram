LAYOUT_PARAM_TASK = """
================================================================================
# LayoutImplementationAgent Task: Generate Layout Props
================================================================================

## Your Mission

You are the **Layout Engineer**. Your inputs are:
1.  **Concept Map**: The structural data containing Groups, Nodes, and Relations. 

```json
{hierarchy_data}
```

2.  **Design Blueprint**: The high-level design strategy defined by the Architect, contains design principles with specific decisions.

```json
{specification_data}
```

Your goal is to output a single JSON dictionary mapping every `group_id` to its specific **5 layout properties**.

## The Bridge: From Blueprint to Props

You must interpret the Blueprint's principles to determine the values for specific keys.

| Blueprint Principle | Target JSON Key | Value Domain (Strict) | Meaning |
|:---|:---|:---|:---|
| **Flow Strategy** | `member_layout_arrangement` | `"Top-Down"`, `"Left-Right"` | Direction of flow. |
| **Spatial Breathing** | `member_layout_padding` | `"5px"`, `"10px"`, `"20px"` | Inner spacing. |
| **Spatial Breathing** | `member_layout_margin` | `"5px"`, `"10px"`, `"20px"` | Outer spacing. |
| **Alignment & Balance** | `member_layout_alignment` | `"ratio"`, `"median"`, `"tail"` | Width constraint logic. |
| **Depth & Layering** | `member_layout_index` | Integer (e.g., 0, 10, 20) | Z-Index / Layering. |

### Detailed Property Definitions

1.  **`member_layout_arrangement`**:
    - Consult `flow_strategy_principle` in Blueprint.
    - Check if the Blueprint specifies rules based on `group_relation` (e.g., "parallel" vs "exemplification") or `level`.

2.  **`member_layout_padding` & `member_layout_margin`**:
    - Consult `spatial_breathing_principle` in Blueprint.
    - Apply rules based on Hierarchy (Root vs Leaf) or Group Type (Container vs List).
    - **Note**: Output must be a string with units (e.g., `"20px"`).

3.  **`member_layout_alignment`**:
    - Consult `alignment_balance_principle` in Blueprint.
    - **`ratio`**: Forces narrow columns (short width limit). Use for Lists/Exemplification.
    - **`median`**: Standard balance. Use for Grids/Parallel.
    - **`tail`**: Wide spreading. Use for Hierarchical flows with arrows.

4.  **`member_layout_index`**:
    - Consult `depth_layering_principle` in Blueprint.
    - Calculate based on nesting level. Usually `Base + (Level * Step)`.
    - Ensure children have a HIGHER index than their parents.

================================================================================
# Implementation Logic (Step-by-Step)
================================================================================

1.  **Traverse** the Concept Map recursively.
2.  For each **Group**:
    a.  Identify its **Level** (0=Root, 1=Child, etc.).
    b.  Identify its **Semantic Type** (`group_relation`: "parallel", "exemplification", "hierarchical").
    c.  **Look up** the corresponding rule in the `Design Blueprint`.
    d.  **Assign** the 5 discrete values.
3.  **Validate**:
    - Ensure `padding` and `margin` are exactly "5px", "10px", or "20px".
    - Ensure `arrangement` is exactly "Top-Down" or "Left-Right".
    - Ensure `alignment` is exactly "ratio", "median", or "tail".

================================================================================
# Output Format
================================================================================

Output a **Single Flat JSON Dictionary**.
- Key: The `id` of the Group (e.g., "G_AI").
- Value: A dictionary containing the 5 properties.

**Output Example:**
```json
{
  "G_AI": {
    "member_layout_padding": "20px",
    "member_layout_margin": "20px",
    "member_layout_arrangement": "Left-Right",
    "member_layout_alignment": "median",
    "member_layout_index": 0
  },
  "G_Applications": {
    "member_layout_padding": "10px",
    "member_layout_margin": "5px",
    "member_layout_arrangement": "Top-Down",
    "member_layout_alignment": "ratio",
    "member_layout_index": 10
  },
  "G_Components": {
    "member_layout_padding": "10px",
    "member_layout_margin": "10px",
    "member_layout_arrangement": "Top-Down",
    "member_layout_alignment": "median",
    "member_layout_index": 10
  }
}
```

**Constraints:**
- Return ONLY valid JSON.
- Do NOT encompass the JSON in markdown code blocks if possible, or ensure it is easily parsable.
- Do NOT miss any group defined in the input Concept Map.
"""
