"""Concept Map Visualizer for displaying Text2Diagram workflow outputs."""

from __future__ import annotations

import json
import logging
from typing import Dict, Any, List, Optional, Tuple
import os

try:
    import networkx as nx
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

try:
    import graphviz
    GRAPHVIZ_AVAILABLE = True
except ImportError:
    GRAPHVIZ_AVAILABLE = False

logger = logging.getLogger(__name__)


class ConceptMapVisualizer:
    """Visualizes concept maps from Text2Diagram workflow outputs."""
    
    def __init__(self, style: str = "modern"):
        """
        Initialize the visualizer.
        
        Args:
            style: Visual style ('modern', 'minimal', 'detailed')
        """
        self.style = style
        self.color_scheme = {
            3: "#FF6B6B",  # Priority layer - Red
            2: "#4ECDC4",  # Secondary layer - Teal
            1: "#45B7D1",  # Tertiary layer - Blue
            "edge_high": "#2C3E50",  # Dark gray for high significance edges
            "edge_medium": "#7F8C8D",  # Medium gray for medium significance
            "edge_low": "#BDC3C7",   # Light gray for low significance
        }
        self.node_colors = {
            "theory": "#FF6B6B",
            "process": "#4ECDC4", 
            "task": "#45B7D1",
            "entity": "#96CEB4",
            "metric": "#FFEAA7",
            "dataset": "#DDA0DD",
            "tool": "#98D8C8",
            "context": "#F7DC6F"
        }

    def visualize_text(self, concept_map: Dict[str, Any], max_nodes: int = 20) -> str:
        """
        Create a text-based visualization of the concept map.
        
        Args:
            concept_map: The concept map from workflow output
            max_nodes: Maximum number of nodes to display
            
        Returns:
            Formatted text representation
        """
        if not concept_map or 'nodes' not in concept_map:
            return "No concept map data available"
            
        nodes = concept_map.get('nodes', [])
        edges = concept_map.get('edges', [])
        views = concept_map.get('views', [])
        
        output = []
        output.append("=" * 60)
        output.append("CONCEPT MAP VISUALIZATION")
        output.append("=" * 60)
        
        if views:
            output.append(f"Available Views: {', '.join(views)}")
            output.append("")
        
        # Group nodes by significance
        nodes_by_significance = {3: [], 2: [], 1: []}
        for node in nodes:
            sig = node.get('significance', 1)
            if sig in nodes_by_significance:
                nodes_by_significance[sig].append(node)
        
        # Display nodes by layer
        layer_names = {3: "🎯 PRIORITY LAYER (Core Concepts)", 
                      2: "🔧 SECONDARY LAYER (Supporting Concepts)", 
                      1: "📋 TERTIARY LAYER (Contextual Elements)"}
        
        for sig in [3, 2, 1]:
            if nodes_by_significance[sig]:
                output.append(f"\n{layer_names[sig]}")
                output.append("-" * len(layer_names[sig]))
                
                for i, node in enumerate(nodes_by_significance[sig][:max_nodes//3]):
                    label = node.get('label', 'Unknown')
                    node_type = node.get('type', 'unknown')
                    mentions = len(node.get('mentions', []))
                    output.append(f"  {i+1}. {label} ({node_type}) - mentioned in {mentions} sentences")
        
        # Display relationships
        if edges:
            output.append(f"\n🔗 RELATIONSHIPS ({len(edges)} total)")
            output.append("-" * 30)
            
            # Group edges by significance
            edges_by_sig = {3: [], 2: [], 1: []}
            for edge in edges:
                sig = edge.get('significance', 1)
                if sig in edges_by_sig:
                    edges_by_sig[sig].append(edge)
            
            for sig in [3, 2, 1]:
                if edges_by_sig[sig]:
                    output.append(f"\nSignificance {sig}:")
                    for i, edge in enumerate(edges_by_sig[sig][:5]):  # Show top 5 per significance
                        source = edge.get('source', 'Unknown')
                        target = edge.get('target', 'Unknown')
                        relation = edge.get('relation', 'related_to')
                        modality = edge.get('modality', 'may')
                        output.append(f"  {source} → {target} [{relation}] ({modality})")
        
        return "\n".join(output)

    def visualize_networkx(self, concept_map: Dict[str, Any], output_path: str = "concept_map.png", 
                          view_filter: Optional[List[str]] = None) -> bool:
        """
        Create a network visualization using NetworkX and matplotlib.
        
        Args:
            concept_map: The concept map from workflow output
            output_path: Path to save the visualization
            view_filter: Optional list of views to filter by
            
        Returns:
            True if successful, False otherwise
        """
        if not NETWORKX_AVAILABLE:
            logger.warning("NetworkX/matplotlib not available. Install with: pip install networkx matplotlib")
            return False
            
        if not concept_map or 'nodes' not in concept_map:
            logger.error("Invalid concept map data")
            return False
        
        try:
            # Create directed graph
            G = nx.DiGraph()
            
            # Add nodes
            nodes = concept_map.get('nodes', [])
            for node in nodes:
                node_id = node.get('node_id')
                label = node.get('label', node_id)
                node_type = node.get('type', 'unknown')
                significance = node.get('significance', 1)
                
                G.add_node(node_id, label=label, type=node_type, significance=significance)
            
            # Add edges (filtered by view if specified)
            edges = concept_map.get('edges', [])
            for edge in edges:
                if view_filter:
                    edge_views = edge.get('view_tags', [])
                    if not any(view in edge_views for view in view_filter):
                        continue
                
                source = edge.get('source')
                target = edge.get('target')
                relation = edge.get('relation', 'related_to')
                significance = edge.get('significance', 1)
                
                if source and target and source in G and target in G:
                    G.add_edge(source, target, relation=relation, significance=significance)
            
            # Create visualization
            plt.figure(figsize=(16, 12))
            
            # Layout
            pos = nx.spring_layout(G, k=3, iterations=50, seed=42)
            
            # Draw nodes by significance
            for sig in [3, 2, 1]:
                nodes_sig = [n for n, d in G.nodes(data=True) if d.get('significance') == sig]
                if nodes_sig:
                    node_colors = [self.node_colors.get(G.nodes[n].get('type', 'entity'), 
                                                      self.color_scheme[sig]) for n in nodes_sig]
                    node_sizes = [2000 if sig == 3 else 1500 if sig == 2 else 1000 for _ in nodes_sig]
                    
                    nx.draw_networkx_nodes(G, pos, nodelist=nodes_sig, 
                                         node_color=node_colors, node_size=node_sizes,
                                         alpha=0.8, linewidths=2, edgecolors='white')
            
            # Draw edges by significance
            for sig in [3, 2, 1]:
                edges_sig = [(u, v) for u, v, d in G.edges(data=True) if d.get('significance') == sig]
                if edges_sig:
                    edge_color = self.color_scheme[f'edge_{"high" if sig == 3 else "medium" if sig == 2 else "low"}']
                    edge_width = 3 if sig == 3 else 2 if sig == 2 else 1
                    
                    nx.draw_networkx_edges(G, pos, edgelist=edges_sig, 
                                         edge_color=edge_color, width=edge_width,
                                         alpha=0.7, arrows=True, arrowsize=20, 
                                         arrowstyle='->', connectionstyle='arc3,rad=0.1')
            
            # Draw labels
            labels = nx.get_node_attributes(G, 'label')
            nx.draw_networkx_labels(G, pos, labels, font_size=10, font_weight='bold',
                                  bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            # Draw edge labels
            edge_labels = nx.get_edge_attributes(G, 'relation')
            nx.draw_networkx_edge_labels(G, pos, edge_labels, font_size=8, alpha=0.7)
            
            # Legend
            legend_elements = [
                mpatches.Patch(color=self.color_scheme[3], label='Priority Layer (3)'),
                mpatches.Patch(color=self.color_scheme[2], label='Secondary Layer (2)'),
                mpatches.Patch(color=self.color_scheme[1], label='Tertiary Layer (1)')
            ]
            
            # Add node type legend if we have different types
            node_types = set(nx.get_node_attributes(G, 'type').values())
            for node_type in node_types:
                if node_type in self.node_colors:
                    legend_elements.append(
                        mpatches.Patch(color=self.node_colors[node_type], label=f'{node_type.title()}')
                    )
            
            plt.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.15, 1))
            
            # Title and layout
            views = concept_map.get('views', [])
            view_str = f" - Views: {', '.join(views)}" if views else ""
            plt.title(f"Concept Map Visualization{view_str}", fontsize=16, fontweight='bold', pad=20)
            plt.axis('off')
            plt.tight_layout()
            
            # Save figure
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"Concept map visualization saved to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating NetworkX visualization: {e}")
            return False

    def visualize_graphviz(self, concept_map: Dict[str, Any], output_path: str = "concept_map.dot",
                          view_filter: Optional[List[str]] = None) -> bool:
        """
        Create a Graphviz visualization.
        
        Args:
            concept_map: The concept map from workflow output
            output_path: Path to save the Graphviz file
            view_filter: Optional list of views to filter by
            
        Returns:
            True if successful, False otherwise
        """
        if not GRAPHVIZ_AVAILABLE:
            logger.warning("Graphviz not available. Install with: pip install graphviz")
            return False
            
        if not concept_map or 'nodes' not in concept_map:
            logger.error("Invalid concept map data")
            return False
        
        try:
            # Create directed graph
            dot = graphviz.Digraph(comment='Concept Map')
            dot.attr(rankdir='TB', size='12,8', dpi='300')
            dot.attr('node', shape='box', style='rounded,filled', fontname='Arial')
            dot.attr('edge', fontname='Arial', fontsize='10')
            
            # Add nodes
            nodes = concept_map.get('nodes', [])
            for node in nodes:
                node_id = node.get('node_id')
                label = node.get('label', node_id)
                node_type = node.get('type', 'unknown')
                significance = node.get('significance', 1)
                
                # Node styling based on significance and type
                color = self.node_colors.get(node_type, self.color_scheme[significance])
                fillcolor = color + '40'  # Add transparency
                penwidth = str(significance)
                fontsize = str(12 + significance * 2)
                
                dot.node(node_id, label, 
                        fillcolor=fillcolor, color=color, 
                        penwidth=penwidth, fontsize=fontsize)
            
            # Add edges (filtered by view if specified)
            edges = concept_map.get('edges', [])
            for edge in edges:
                if view_filter:
                    edge_views = edge.get('view_tags', [])
                    if not any(view in edge_views for view in view_filter):
                        continue
                
                source = edge.get('source')
                target = edge.get('target')
                relation = edge.get('relation', 'related_to')
                significance = edge.get('significance', 1)
                modality = edge.get('modality', 'may')
                
                if source and target:
                    # Edge styling
                    color = self.color_scheme[f'edge_{"high" if significance == 3 else "medium" if significance == 2 else "low"}']
                    penwidth = str(significance)
                    style = 'solid' if significance == 3 else 'dashed' if significance == 2 else 'dotted'
                    
                    edge_label = f"{relation}\n({modality})" if modality != 'may' else relation
                    
                    dot.edge(source, target, edge_label,
                            color=color, penwidth=penwidth, style=style)
            
            # Save Graphviz file
            dot.save(output_path)
            logger.info(f"Graphviz file saved to {output_path}")
            
            # Try to render if possible
            try:
                png_path = output_path.replace('.dot', '.png')
                dot.render(output_path.replace('.dot', ''), format='png', cleanup=True)
                logger.info(f"Graphviz visualization rendered to {png_path}")
            except Exception as render_error:
                logger.warning(f"Could not render Graphviz file: {render_error}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating Graphviz visualization: {e}")
            return False

    def create_interactive_html(self, concept_map: Dict[str, Any], output_path: str = "concept_map.html",
                               view_filter: Optional[List[str]] = None) -> bool:
        """
        Create an interactive HTML visualization using D3.js.
        
        Args:
            concept_map: The concept map from workflow output
            output_path: Path to save the HTML file
            view_filter: Optional list of views to filter by
            
        Returns:
            True if successful, False otherwise
        """
        if not concept_map or 'nodes' not in concept_map:
            logger.error("Invalid concept map data")
            return False
        
        try:
            # Prepare data for D3.js
            nodes_data = []
            links_data = []
            
            # Process nodes
            nodes = concept_map.get('nodes', [])
            for node in nodes:
                node_id = node.get('node_id')
                nodes_data.append({
                    'id': node_id,
                    'label': node.get('label', node_id),
                    'type': node.get('type', 'unknown'),
                    'significance': node.get('significance', 1),
                    'group': node.get('significance', 1)
                })
            
            # Process edges
            edges = concept_map.get('edges', [])
            for edge in edges:
                if view_filter:
                    edge_views = edge.get('view_tags', [])
                    if not any(view in edge_views for view in view_filter):
                        continue
                
                links_data.append({
                    'source': edge.get('source'),
                    'target': edge.get('target'),
                    'relation': edge.get('relation', 'related_to'),
                    'significance': edge.get('significance', 1),
                    'modality': edge.get('modality', 'may'),
                    'value': edge.get('significance', 1)
                })
            
            # Create HTML with embedded D3.js
            html_content = self._generate_d3_html(nodes_data, links_data, concept_map.get('views', []))
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"Interactive HTML visualization saved to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating interactive HTML visualization: {e}")
            return False

    def _generate_d3_html(self, nodes_data: List[Dict], links_data: List[Dict], views: List[str]) -> str:
        """Generate HTML content with embedded D3.js visualization."""
        
        # Color mapping for D3
        color_mapping = {
            3: "#FF6B6B",  # Priority layer - Red
            2: "#4ECDC4",  # Secondary layer - Teal  
            1: "#45B7D1"   # Tertiary layer - Blue
        }
        
        views_json = json.dumps(views)
        nodes_json = json.dumps(nodes_data)
        links_json = json.dumps(links_data)
        
        html_template = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Interactive Concept Map</title>
    <meta charset="utf-8">
    <script source="https://d3js.org/d3.v7.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f8f9fa; }}
        #visualization {{ background: white; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .node {{ cursor: pointer; }}
        .node circle {{ stroke: #fff; stroke-width: 2px; }}
        .node text {{ font-size: 12px; font-weight: bold; text-anchor: middle; dominant-baseline: central; }}
        .link {{ stroke: #999; stroke-opacity: 0.6; }}
        .link-label {{ font-size: 10px; fill: #666; text-anchor: middle; }}
        .tooltip {{ position: absolute; text-align: left; padding: 10px; font-size: 12px; 
                   background: rgba(0, 0, 0, 0.8); color: white; border-radius: 5px; 
                   pointer-events: none; opacity: 0; transition: opacity 0.3s; }}
        .controls {{ margin-bottom: 20px; }}
        .controls button {{ margin-right: 10px; padding: 8px 16px; border: none; 
                           border-radius: 4px; background: #007bff; color: white; cursor: pointer; }}
        .controls button:hover {{ background: #0056b3; }}
        .legend {{ margin-top: 20px; padding: 15px; background: white; border-radius: 8px; }}
        .legend-item {{ display: inline-block; margin-right: 20px; }}
        .legend-color {{ display: inline-block; width: 16px; height: 16px; border-radius: 50%; margin-right: 8px; vertical-align: middle; }}
    </style>
</head>
<body>
    <h1>Interactive Concept Map Visualization</h1>
    <div class="controls">
        <button onclick="resetSimulation()">Reset Layout</button>
        <button onclick="toggleLabels()">Toggle Labels</button>
        <span>Views: {views_json}</span>
    </div>
    <div id="visualization"></div>
    <div class="tooltip"></div>
    
    <div class="legend">
        <h3>Legend</h3>
        <div class="legend-item">
            <span class="legend-color" style="background-color: {color_mapping[3]}"></span>
            Priority Layer (Core Concepts)
        </div>
        <div class="legend-item">
            <span class="legend-color" style="background-color: {color_mapping[2]}"></span>
            Secondary Layer (Supporting Concepts)
        </div>
        <div class="legend-item">
            <span class="legend-color" style="background-color: {color_mapping[1]}"></span>
            Tertiary Layer (Contextual Elements)
        </div>
    </div>

    <script>
        // Data
        const nodes = {nodes_json};
        const links = {links_json};
        
        // Dimensions
        const width = 1200;
        const height = 800;
        
        // Color scale
        const colorScale = d3.scaleOrdinal()
            .domain([1, 2, 3])
            .range(["{color_mapping[1]}", "{color_mapping[2]}", "{color_mapping[3]}"]);
        
        // Create SVG
        const svg = d3.select("#visualization")
            .append("svg")
            .attr("width", width)
            .attr("height", height);
        
        // Create simulation
        const simulation = d3.forceSimulation(nodes)
            .force("link", d3.forceLink(links).id(d => d.id).distance(100))
            .force("charge", d3.forceManyBody().strength(-300))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collision", d3.forceCollide().radius(d => 20 + d.significance * 5));
        
        // Create links
        const link = svg.append("g")
            .selectAll("line")
            .data(links)
            .enter().append("line")
            .attr("class", "link")
            .attr("stroke-width", d => d.significance);
        
        // Create link labels
        const linkLabel = svg.append("g")
            .selectAll("text")
            .data(links)
            .enter().append("text")
            .attr("class", "link-label")
            .text(d => d.relation);
        
        // Create nodes
        const node = svg.append("g")
            .selectAll("g")
            .data(nodes)
            .enter().append("g")
            .attr("class", "node")
            .call(d3.drag()
                .on("start", dragstarted)
                .on("drag", dragged)
                .on("end", dragended));
        
        // Add circles to nodes
        node.append("circle")
            .attr("r", d => 15 + d.significance * 5)
            .attr("fill", d => colorScale(d.significance));
        
        // Add labels to nodes
        node.append("text")
            .attr("class", "node-label")
            .text(d => d.label);
        
        // Tooltip
        const tooltip = d3.select(".tooltip");
        
        node.on("mouseover", function(event, d) {{
            tooltip.transition().duration(200).style("opacity", .9);
            tooltip.html(`<strong>${d.label}</strong><br/>
                         Type: ${d.type}<br/>
                         Significance: ${d.significance}<br/>
                         ID: ${d.id}`)
                .style("left", (event.pageX + 10) + "px")
                .style("top", (event.pageY - 28) + "px");
        }})
        .on("mouseout", function(d) {{
            tooltip.transition().duration(500).style("opacity", 0);
        }});
        
        // Update positions on tick
        simulation.on("tick", () => {{
            link
                .attr("x1", d => d.source.x)
                .attr("y1", d => d.source.y)
                .attr("x2", d => d.target.x)
                .attr("y2", d => d.target.y);
            
            linkLabel
                .attr("x", d => (d.source.x + d.target.x) / 2)
                .attr("y", d => (d.source.y + d.target.y) / 2);
            
            node.attr("transform", d => `translate(${d.x},${d.y})`);
        }});
        
        // Drag functions
        function dragstarted(event, d) {{
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }}
        
        function dragged(event, d) {{
            d.fx = event.x;
            d.fy = event.y;
        }}
        
        function dragended(event, d) {{
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }}
        
        // Control functions
        function resetSimulation() {{
            simulation.alpha(1).restart();
        }}
        
        function toggleLabels() {{
            const labels = svg.selectAll(".node-label");
            labels.style("opacity", labels.style("opacity") == "0" ? "1" : "0");
        }}
    </script>
</body>
</html>
"""
        
        return html_template

    def visualize_all_formats(self, concept_map: Dict[str, Any], base_output_path: str = "concept_map",
                             view_filter: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        Create visualizations in all available formats.
        
        Args:
            concept_map: The concept map from workflow output
            base_output_path: Base path for output files (extensions will be added)
            view_filter: Optional list of views to filter by
            
        Returns:
            Dictionary with format names as keys and success status as values
        """
        results = {}
        
        # Text visualization
        text_output = base_output_path + "_text.txt"
        try:
            text_vis = self.visualize_text(concept_map)
            with open(text_output, 'w', encoding='utf-8') as f:
                f.write(text_vis)
            results['text'] = True
            logger.info(f"Text visualization saved to {text_output}")
        except Exception as e:
            logger.error(f"Failed to create text visualization: {e}")
            results['text'] = False
        
        # NetworkX visualization
        networkx_output = base_output_path + "_networkx.png"
        results['networkx'] = self.visualize_networkx(concept_map, networkx_output, view_filter)
        
        # Graphviz visualization
        if GRAPHVIZ_AVAILABLE:
            graphviz_output = base_output_path + "_graphviz.dot"
            results['graphviz'] = self.visualize_graphviz(concept_map, graphviz_output, view_filter)
        else:
            results['graphviz'] = False
        
        # Interactive HTML visualization
        html_output = base_output_path + "_interactive.html"
        results['interactive_html'] = self.create_interactive_html(concept_map, html_output, view_filter)
        
        return results


def visualize_workflow_output(workflow_state, output_dir: str = "visualizations", 
                             base_name: str = "concept_map") -> Dict[str, bool]:
    """
    Convenience function to visualize workflow output.
    
    Args:
        workflow_state: WorkflowState object containing concept_map
        output_dir: Directory to save visualizations
        base_name: Base name for output files
        
    Returns:
        Dictionary with format names as keys and success status as values
    """
    if not hasattr(workflow_state, 'concept_map') or not workflow_state.concept_map:
        logger.error("Workflow state does not contain concept map data")
        return {}
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Create visualizer
    visualizer = ConceptMapVisualizer()
    
    # Generate all visualizations
    base_path = os.path.join(output_dir, base_name)
    results = visualizer.visualize_all_formats(workflow_state.concept_map, base_path)
    
    # Print summary
    print(f"\n=== Visualization Summary ===")
    for format_name, success in results.items():
        status = "✓" if success else "✗"
        print(f"{status} {format_name.title()}: {base_path}_{format_name}.{get_format_extension(format_name)}")
    
    return results


def get_format_extension(format_name: str) -> str:
    """Get file extension for visualization format."""
    extensions = {
        'text': 'txt',
        'networkx': 'png',
        'graphviz': 'dot',
        'interactive_html': 'html'
    }
    return extensions.get(format_name, 'txt')


# Example usage function
def demonstrate_visualizer():
    """Demonstrate the visualizer with sample data."""
    
    # Sample concept map data (similar to what workflow would produce)
    sample_concept_map = {
        "doc_id": "sample_doc",
        "views": ["taxonomy", "pipeline", "causal"],
        "nodes": [
            {"node_id": "N1", "label": "Artificial Intelligence", "type": "theory", "significance": 3},
            {"node_id": "N2", "label": "Machine Learning", "type": "process", "significance": 3},
            {"node_id": "N3", "label": "Deep Learning", "type": "process", "significance": 2},
            {"node_id": "N4", "label": "Neural Networks", "type": "entity", "significance": 2},
            {"node_id": "N5", "label": "Healthcare", "type": "context", "significance": 1},
            {"node_id": "N6", "label": "Efficiency", "type": "metric", "significance": 1}
        ],
        "edges": [
            {"edge_id": "E1", "source": "N1", "target": "N2", "relation": "includes", "significance": 3, "modality": "must", "view_tags": ["taxonomy"]},
            {"edge_id": "E2", "source": "N2", "target": "N3", "relation": "enables", "significance": 3, "modality": "tends_to", "view_tags": ["pipeline"]},
            {"edge_id": "E3", "source": "N3", "target": "N4", "relation": "uses", "significance": 2, "modality": "must", "view_tags": ["pipeline"]},
            {"edge_id": "E4", "source": "N1", "target": "N5", "relation": "applied_to", "significance": 1, "modality": "may", "view_tags": ["causal"]},
            {"edge_id": "E5", "source": "N1", "target": "N6", "relation": "improves", "significance": 2, "modality": "tends_to", "view_tags": ["causal"]}
        ]
    }
    
    # Create visualizer and generate outputs
    visualizer = ConceptMapVisualizer()
    results = visualizer.visualize_all_formats(sample_concept_map, "sample_concept_map")
    
    # Also show text visualization in console
    print("\n" + visualizer.visualize_text(sample_concept_map))
    
    return results


if __name__ == "__main__":
    # Demonstrate the visualizer
    demonstrate_visualizer()
