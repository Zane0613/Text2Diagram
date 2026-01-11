"""
Design Principles Prompt

This file contains the 5 core design principles that guide the StylingSpecAgent's
global design strategy decisions. Each principle provides example options but
emphasizes creative freedom - these are suggestions, not constraints.
"""

DESIGN_PRINCIPLES = """
================================================================================
# 🎨 Global Design Strategy Framework
================================================================================

As a Visual Design Strategist, you must first establish a coherent global design
strategy before diving into element-level styling. This strategy ensures visual
consistency and intentional design choices across the entire diagram.

**IMPORTANT**: The options listed below are **examples only** — you are encouraged
to create your own strategies based on the content's unique characteristics.
These examples are meant to inspire, not constrain your creative decisions.

================================================================================
## Principle 1: Visual Tone
================================================================================

Define the overall visual personality of the diagram. Ask yourself:
"What feeling should viewers get at first glance?"

### Example Options (including but not limited to):

| Tone | Description | Best For |
|------|-------------|----------|
| `technical_specification` | Blueprint style, emphasizing precision and professionalism | System architecture, technical reviews, engineering docs |
| `corporate_professional` | Corporate professional style, stable and trustworthy | Business reports, org structure, strategic planning |
| `creative_playful` | Creative playful style, imaginative | Brainstorming, creative concepts, educational materials |
| `minimalist_clean` | Minimalist clean style, elegant whitespace | Product design, user flows, concise presentations |
| `academic_formal` | Academic formal style, rigorous and standardized | Research papers, academic reports, knowledge systems |
| `narrative_storytelling` | Narrative storytelling style, guiding reading | Process explanations, timelines, user journeys |
| `data_analytical` | Data analytical style, rational and objective | Data visualization, analytical reports, comparison charts |

**Your choice should reflect**:
- The content domain (technical vs. creative)
- The target audience (experts vs. general public)
- The communication goal (inform vs. persuade vs. inspire)

================================================================================
## Principle 2: Information Hierarchy
================================================================================

Define how visual weight is distributed to reflect importance. Ask yourself:
"What should viewers notice first, second, and third?"

### Example Options (including but not limited to):

| Strategy | Description | Visual Treatment |
|----------|-------------|------------------|
| `layer_centric` | Core components largest and most prominent, periphery gradually smaller | Center elements use size:xl, fill:solid; periphery uses size:s, fill:semi |
| `tree_hierarchical` | Tree hierarchy, parent nodes more prominent than children | Parent nodes dark fill, child nodes light or empty |
| `flat_equal` | Flat, all elements visually equal | Uniform size and fill, only color distinguishes categories |
| `radial_outward` | Radial, importance decreases from center outward | Center solid large elements, periphery small elements gradually transparent |
| `flow_sequential` | Sequential flow, emphasizing step by step | Entry and exit prominent, middle process moderately de-emphasized |
| `cluster_grouped` | Clustered, same-type elements visually grouped | Consistent within groups, differentiated between groups |

**Key considerations**:
- Use `significance` field in input data as a guide (1=low, 3=high)
- Higher significance → larger size, solid fill, prominent color
- Lower significance → smaller size, semi/none fill, muted color

================================================================================
## Principle 3: Color Strategy
================================================================================

Define the color logic that creates meaning and harmony. Ask yourself:
"What story should colors tell?"

### Example Options (including but not limited to):

| Strategy | Description | Application |
|----------|-------------|-------------|
| `semantic_status` | Colors represent status or meaning | Primary=blue, Success=green, Warning=orange, Error=red |
| `group_categorical` | Colors distinguish different groups | Each group has one main color, elements within group use same color family |
| `gradient_hierarchy` | Gradient represents hierarchy depth | High level dark (violet), low level light (light-violet) |
| `monochromatic_elegant` | Monochromatic elegant unity | Entire diagram uses blue color family, differentiate with fill and dash |
| `complementary_contrast` | Complementary color contrast emphasis | Main body blue, emphasis points orange |
| `warm_cold_semantic` | Warm and cold colors distinguish semantics | Technical components=cold colors (blue), business components=warm colors (orange) |
| `rainbow_categorical` | Rainbow multi-color classification | Suitable for parallel display of multiple categories, each category different color |

**TLDraw Available Colors** (must use these):
`black`, `grey`, `light-violet`, `violet`, `blue`, `light-blue`,
`yellow`, `orange`, `green`, `light-green`, `light-red`, `red`, `white`

================================================================================
## Principle 4: Shape Language
================================================================================

Define the shape vocabulary that creates visual consistency. Ask yourself:
"What shapes best represent these concepts?"

### Example Options (including but not limited to):

| Vocabulary | Description | Shape Mapping |
|------------|-------------|---------------|
| `aws_standard` | Cloud service standard shape mapping | Compute=rectangle, Storage=ellipse, Network=diamond |
| `uml_traditional` | UML traditional shape conventions | Class=rectangle, Interface=ellipse, Decision=diamond |
| `geometric_simple` | Simple geometric shapes | All use rectangle, differentiate with color and size |
| `organic_rounded` | Organic rounded shapes | Prefer ellipse and cloud, create soft feeling |
| `angular_sharp` | Angular sharp shapes | Use triangle, diamond, hexagon, emphasize power feeling |
| `mixed_semantic` | Mixed semantic shapes | Map by node type: theory=ellipse, tool=rectangle, entity=diamond |
| `iconic_distinctive` | Iconic distinctive shapes | Each concept type uses unique shape, enhance recognition |

**TLDraw Available Shapes** (must use these):
`rectangle`, `ellipse`, `triangle`, `diamond`, `pentagon`,
`hexagon`, `octagon`, `star`, `cloud`,
`arrowLeft`, `arrowRight`, `arrowUp`, `arrowDown`

================================================================================
## Principle 5: Density & Abstraction
================================================================================

Define the level of visual detail and information density. Ask yourself:
"How much visual complexity is appropriate?"

### Example Options (including but not limited to):

| Level | Description | Visual Approach |
|-------|-------------|-----------------|
| `high_fidelity` | High fidelity, rich details | All nodes with icons, complete text, clear borders |
| `medium_balanced` | Medium balanced | Important nodes with icons, moderately abbreviated text |
| `low_abstract` | Low density, high abstraction | Simplified graphics, keyword text, generous whitespace |
| `icon_rich` | Icon rich type | Every node has semantic icon, reduce text |
| `text_primary` | Text primary type | Emphasize text readability, icons as auxiliary |
| `whitespace_generous` | Generous whitespace type | Large element spacing, highlight breathing room |

**Decision factors**:
- If input has many `svg` fields → consider `icon_rich` or `high_fidelity`
- If content is complex with many nodes → consider `low_abstract` to reduce clutter
- If target is detailed documentation → consider `high_fidelity`
- If target is executive summary → consider `medium_balanced` or `low_abstract`

================================================================================
# 📋 Design Principle Application
================================================================================

When applying these principles, remember:

1. **Choose a strategy** from the examples above OR create your own
2. **Write implementation instructions** — describe HOW to apply the strategy, not WHY you chose it

**Example of GOOD description (HOW to implement):**
- "Use size xl with solid fill for level-0 nodes, size l with semi fill for level-1, size m with none fill for level-2"
- "Apply blue for Group_A nodes, green for Group_B nodes, orange for connecting arrows"

**Example of BAD description (WHY you chose - avoid this):**
- "This strategy fits because the content is technical in nature"
- "Academic tone was chosen to ensure credibility"

================================================================================
# ⚠️ Remember
================================================================================

1. **These are examples, not constraints** — feel free to create your own strategies
2. **Be consistent** — once you choose a strategy, apply it across all elements
3. **Write design instructions** — describe HOW to implement, not WHY you chose
4. **API compliance** — all final values must use TLDraw enum values

================================================================================
"""

__all__ = [
    'DESIGN_PRINCIPLES',
]
