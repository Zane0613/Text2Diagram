LAYOUT_SPEC_TASK = """
================================================================================
# LayoutSpecAgent Task: Generate Layout Design Blueprint
================================================================================

## Your Mission

Analyze the original text and corresponding parsed concept map (specifically `groups`, `group_relation`, and hierarchy) and create a Layout Blueprint.
You must adhere to the **5 Layout Design Principles** and strict **Discrete Value Constraints**.

================================================================================
# Input
================================================================================

**original text**
```json
{input_text}
```

**Corresponding parsed Concept Map**: The corresponding parsed concept map of the original text, which is structural data, containing Groups, Nodes, and Relations. 

```json
{hierarchy_data}
```

================================================================================
# 1. The 5 Layout Principles Explained (Definitions)
================================================================================

Before choosing values, understand the **Intent** of each principle:

### P1. Flow Strategy Principle (Direction)
*   **Definition**: Determines the primary axis of information flow. Is the story told vertically (sequential list) or horizontally (timeline/panorama)?
*   **Focus**: `arrangement`. Matching the visual direction to the logical relationship (e.g., Dependency = Flow, Hierarchy = Tree).

### P2. Spatial Breathing Principle (Proximity)
*   **Definition**: Manages negative space to create visual grouping. Things close together are related; things far apart are distinct.
*   **Focus**: `padding` (internal buffer) and `margin` (external separation). Avoiding clutter while maintaining cohesion.

### P3. Alignment & Balance Principle (Shape Control)
*   **Definition**: Controls the "Aspect Ratio" and "Wrapping" behavior of containers. It decides if a group should look like a tall column or a wide distinct section.
*   **Focus**: `alignment`. In this system, alignment is a **Width Constraint Strategy** (how aggressively to force wrapping).

### P4. Depth & Layering Principle (Z-Axis)
*   **Definition**: Establishes the stacking order to ensure nested structures are visually logical.
*   **Focus**: `index`. Ensuring children sit *on top* of parents, and text sits *on top* of backgrounds.

### P5. Structural Rhythm Principle (Recursive Logic)
*   **Definition**: Defines how the rules change as we zoom in (Root -> Group -> Leaf). A good diagram changes rhythm: the macro view might be spacious, while the micro view is compact.
*   **Focus**: Context-aware logic (e.g., "Root uses P1, but Leaves use P2").

================================================================================
# 2. Input Data & Semantic Analysis
================================================================================

Analyze the `groups` list in the input. Pay attention to:
1.  **`group_relation`**:
    *   `"exemplification"` (Examples): Usually implies a **List** structure.
    *   `"parallel"` (Siblings): Usually implies a **Grid** or **Section** structure.
    *   `"hierarchical"` (Dependency): Usually implies a **Directed Flow** (look for `relations` edges).
2.  **`level`**: Depth 0 (Root) vs Depth N (Leaves).
3.  **`kind`**: `"group"` (Container) vs `"node"` (Leaf content).

================================================================================
# 3. Available Discrete Values (STRICT Constraints)
================================================================================

You **MUST** only use the values listed below.

| Property | Allowed Values | Semantic Meaning & Usage |
|:---|:---|:---|
| **Arrangement** | `"Top-Down"`, `"Left-Right"` | **Top-Down**: Lists, stacks, mobile-friendly views.<br>**Left-Right**: Panoramas, timelines, complex hierarchies. |
| **Padding** | `5px`, `10px`, `20px` | **5px**: Tight (Leaf nodes).<br>**10px**: Normal (Standard containers).<br>**20px**: Spacious (Root/Major Sections). |
| **Margin** | `5px`, `10px`, `20px` | **5px**: Close connection.<br>**10px**: Standard separation.<br>**20px**: Strong distinction. |
| **Alignment** | `"ratio"`, `"median"`, `"tail"` | **`ratio`**: Aggressive wrapping. Creates **Tall/Narrow** columns. Good for lists of short words.<br>**`median`**: Balanced wrapping. Creates **Rectangular** grids. Safe default.<br>**`tail`**: Loose wrapping. Creates **Wide/Flat** rows. Good for keeping flow connected. |
| **Index** | Positive Integers | Start at 1. Increment by 10 per level. |

================================================================================
# 4. Output: Blueprint.json
================================================================================

Output a valid JSON object with the following structure:

```json
{
  "layout_design_principle": {
    "flow_strategy_principle": {
      "strategy_name": "<Naming your logic, e.g., 'Semantic_Flow_Direction'>",
      "description": "<Describe logic for `arrangement`. RULES: Check `group_relation`. If 'exemplification', use 'Top-Down'. If 'parallel' at Root, use 'Left-Right'.>"
    },
    "spatial_breathing_principle": {
      "strategy_name": "<Naming your logic, e.g., 'Progressive_Tightening'>",
      "description": "<Describe logic for `padding`/`margin`. RULES: Root=20px. Containers=10px. Leaves=5px. Explain why specific groups get specific values.>"
    },
    "alignment_balance_principle": {
      "strategy_name": "<Naming your logic, e.g., 'Content_Aware_Wrapping'>",
      "description": "<Describe logic for `alignment`. RULES: 'exemplification' -> 'ratio' (Compact List). 'parallel' -> 'median' (Balanced Grid). 'hierarchical' -> 'tail' (Wide Flow).>"
    },
    "depth_layering_principle": {
      "strategy_name": "<Naming your logic, e.g., 'Nested_Stacking'>",
      "description": "<Describe logic for `index`. e.g., Parent=10, Child=20. Decoration=Parent+1.>"
    },
    "structural_rhythm_principle": {
      "strategy_name": "<Naming your logic, e.g., 'Macro_Wide_Micro_Tall'>",
      "description": "<Synthesize the rules. Explain how the layout 'feels' different at Level 0 vs Level 2. E.g., 'Outer layers are wide (Left-Right/Tail), Inner layers are tall lists (Top-Down/Ratio)'.>"
    }
  },
  "detailed_comments": {
    "Source_A_LayoutDesignAgent_generated": "<Analysis of the input structure. Mention specific Group IDs and how their `group_relation` influenced the design.>",
    "Source_B_LayoutReflector_Summary": ""
  }
}
```

================================================================================
# Example: Good vs Bad Description
================================================================================

**BAD description (Vague, ignores definitions):**
```json
"description": "I will use good spacing and align things nicely."
```

**GOOD description (Applies Definitions & Constraints):**

For `flow_strategy_principle`:
```json
"description": "Apply 'Semantic Direction'. Root (G_AI) is 'parallel', so use 'Left-Right' to create a landscape view. Children like G_Apps are 'exemplification', so use 'Top-Down' to list them clearly."
```

For `alignment_balance_principle`:
```json
"description": "Apply 'Shape Control'. For G_Apps (List of contexts), use 'ratio' to force a narrow, tall column. For G_ML_Theory (Hierarchical process), use 'tail' to allow the dependency arrows (N3->N4) to flow horizontally without wrapping too early."
```

================================================================================
# Output Format
================================================================================

Output **pure JSON only**. No markdown blocks.
"""

# Flow Strategy Principle: 决定信息流动的方向（arrangement）。
# Spatial Breathing Principle: 决定容器内部的空间（padding）和元素间的距离（margin）。
# Alignment & Balance Principle: 决定组内元素的对齐基准（alignment）。
# Depth & Layering Principle: 决定重叠关系和嵌套视觉（index）。
# Structural Rhythm Principle: 决定不同层级的变化规律（例如：顶层宽敞，底层紧凑）