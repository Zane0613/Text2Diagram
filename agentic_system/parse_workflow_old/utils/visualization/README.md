# Concept Map Visualizer

A comprehensive visualization toolkit for the Text2Diagram workflow outputs. The visualizer can create multiple formats of concept map visualizations including text-based, static images, and interactive HTML.

## Features

### Visualization Formats
- **Text-based**: Console-friendly hierarchical view with color-coded layers
- **NetworkX**: Static PNG images using NetworkX and matplotlib
- **Graphviz**: DOT format files with optional PNG rendering
- **Interactive HTML**: D3.js-powered interactive visualizations with drag-and-drop, zoom, and filtering

### Key Capabilities
- **Layer-based visualization**: Nodes and edges colored by significance (Priority, Secondary, Tertiary)
- **View filtering**: Filter visualizations by specific views (taxonomy, pipeline, causal, etc.)
- **Multiple output formats**: Generate all formats simultaneously or individually
- **Interactive features**: Pan, zoom, drag nodes, toggle labels, tooltips
- **Color-coded legend**: Clear visual distinction between concept types and significance levels

## Installation

### Basic Requirements
The visualizer is included in the Text2Diagram project. Basic text visualization works out of the box.

### Optional Dependencies for Enhanced Visualizations
```bash
# For NetworkX/matplotlib visualizations
pip install networkx matplotlib

# For Graphviz visualizations  
pip install graphviz
# Also install system Graphviz: https://graphviz.org/download/

# For interactive HTML (D3.js is loaded from CDN, no local install needed)
```

## Usage

### Quick Start

```python
from visualization.concept_map_visualizer import ConceptMapVisualizer, visualize_workflow_output
from state import WorkflowState

# After running your workflow...
# state = your_workflow_result

# Method 1: Use the convenience function
results = visualize_workflow_output(state, output_dir="visualizations", base_name="my_concept_map")

# Method 2: Use the visualizer directly
visualizer = ConceptMapVisualizer()
text_output = visualizer.visualize_text(state.concept_map)
print(text_output)
```

### Creating Specific Visualizations

```python
from visualization.concept_map_visualizer import ConceptMapVisualizer

# Initialize visualizer
visualizer = ConceptMapVisualizer(style="modern")  # modern, minimal, or detailed

# Text visualization
text_output = visualizer.visualize_text(concept_map_data)
print(text_output)

# NetworkX visualization (PNG)
success = visualizer.visualize_networkx(concept_map_data, "output.png")

# Interactive HTML visualization
success = visualizer.create_interactive_html(concept_map_data, "interactive.html")

# Filter by specific views
success = visualizer.visualize_networkx(concept_map_data, "pipeline_view.png", view_filter=["pipeline"])
```

### Generate All Formats at Once

```python
# Create all available visualizations
results = visualizer.visualize_all_formats(
    concept_map_data, 
    "my_concept_map",           # base output path
    view_filter=["taxonomy"]    # optional view filtering
)

# Check which formats were successful
for format_name, success in results.items():
    print(f"{format_name}: {'Success' if success else 'Failed'}")
```

## Demo

Run the demo script to see the visualizer in action:

```bash
python demo_visualizer.py
```

This creates sample visualizations in the `demo_visualizations/` folder and displays the text visualization in the console.

## Enhanced Test Workflow

Use the enhanced test workflow that includes visualization:

```bash
python test_workflow_with_viz.py
```

This runs the complete Text2Diagram pipeline and automatically generates all visualization formats.

## Output Formats

### Text Visualization
- Hierarchical display with significance-based grouping
- Color-coded layers in console output
- Relationship summaries with modalities
- Perfect for quick inspection and debugging

### NetworkX Visualization
- Static PNG images
- Spring layout with significance-based styling
- Color-coded nodes by type and significance
- Edge styling based on relationship significance
- Professional appearance suitable for presentations

### Graphviz Visualization
- DOT format for graph editing tools
- Automatic PNG rendering (if Graphviz installed)
- Hierarchical layouts
- Customizable styling

### Interactive HTML
- D3.js-powered force-directed graph
- Drag-and-drop node positioning
- Zoom and pan capabilities
- Hover tooltips with detailed information
- Toggle labels on/off
- Reset layout button
- No server required - runs locally in browser

## Color Scheme

### Significance Layers
- **Priority Layer (3)**: Red (#FF6B6B) - Core concepts
- **Secondary Layer (2)**: Teal (#4ECDC4) - Supporting concepts  
- **Tertiary Layer (1)**: Blue (#45B7D1) - Contextual elements

### Node Types
- **Theory**: Red
- **Process**: Teal
- **Task**: Blue
- **Entity**: Green
- **Metric**: Yellow
- **Dataset**: Purple
- **Tool**: Light teal
- **Context**: Gold

## Integration with Text2Diagram

The visualizer integrates seamlessly with the Text2Diagram workflow:

```python
from parse_workflow.discourse_analyzer import DiscourseAnalyzerAgent
from parse_workflow.concept_canonicalizer import ConceptCanonicalizerAgent
from parse_workflow.relation_inducer import RelationInducerAgent
from parse_workflow.view_synthesizer import ViewSynthesizerAgent
from visualization.concept_map_visualizer import visualize_workflow_output
from state import WorkflowState

# Run your agents...
agents = [discourse_agent, concept_agent, relation_agent, synthesizer_agent]
state = WorkflowState(text="Your text here")

for agent in agents:
    state = agent.flow(state)

# Visualize the final result
results = visualize_workflow_output(state)
```

## Troubleshooting

### NetworkX/matplotlib not working
```bash
pip install networkx matplotlib
```

### Graphviz rendering issues
Install system Graphviz from https://graphviz.org/download/

### Interactive HTML not loading
- Ensure you have internet connection for D3.js CDN
- Check browser console for JavaScript errors
- Try opening in a different browser

### No visualization output
- Check that your workflow state contains valid `concept_map` data
- Verify the concept map has nodes and edges
- Check file permissions for output directory

## Advanced Usage

### Custom Styling
```python
visualizer = ConceptMapVisualizer()
visualizer.color_scheme[3] = "#YourColor"  # Change priority layer color
visualizer.node_colors["theory"] = "#YourTheoryColor"  # Change theory node color
```

### Programmatic Access
```python
# Get visualization data for further processing
text_data = visualizer.visualize_text(concept_map)
# Process text_data further...
```

### Batch Processing
```python
# Visualize multiple concept maps
for i, concept_map in enumerate(concept_maps):
    visualizer.visualize_all_formats(concept_map, f"concept_map_{i}")
```

## Examples

See `demo_visualizer.py` and `test_workflow_with_viz.py` for complete working examples.