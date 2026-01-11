from parse_workflow.discourse_analyzer import DiscourseAnalyzerAgent
from parse_workflow.concept_canonicalizer import ConceptCanonicalizerAgent
from parse_workflow.relation_inducer import RelationInducerAgent
from parse_workflow.view_synthesizer import ViewSynthesizerAgent
from visualization.concept_map_visualizer import ConceptMapVisualizer, visualize_workflow_output
from .state import WorkflowState

from langchain.chat_models import init_chat_model

from dotenv import load_dotenv
import os

load_dotenv()

llm = init_chat_model(
    model="deepseek-chat",
    model_provider="deepseek",
)

# Initialize all agents
discourse_agent = DiscourseAnalyzerAgent(model=llm)
concept_agent = ConceptCanonicalizerAgent(model=llm)
relation_agent = RelationInducerAgent(model=llm)
synthesizer_agent = ViewSynthesizerAgent(model=llm)

# Create initial workflow state with sample text
state = WorkflowState(
    text="""Artificial intelligence (AI) is transforming the world. It has applications in various fields such as healthcare, finance, and transportation. 
    Machine learning is a subset of AI that enables computers to learn from data. Deep learning, which uses neural networks, is a powerful machine learning technique.
    These technologies improve efficiency and accuracy in many tasks. However, they also raise ethical concerns about privacy and job displacement.""",
    doc_id="test_doc_001"
)

print("=== Starting Text2Diagram Workflow ===")
print(f"Input text length: {len(state.text)} characters")
print()

# Stage 1: Discourse Analysis
print("1. Running Discourse Analyzer...")
state = discourse_agent.flow(state)
print("✓ Discourse analysis completed")
print(f"  - Current stage: {state.current_stage}")
print(f"  - Logs: {state.logs[-1]}")
print()

# Stage 2: Concept Canonicalization
print("2. Running Concept Canonicalizer...")
state = concept_agent.flow(state)
print("✓ Concept canonicalization completed")
print(f"  - Current stage: {state.current_stage}")
print(f"  - Logs: {state.logs[-1]}")
print()

# Stage 3: Relation Induction
print("3. Running Relation Inducer...")
state = relation_agent.flow(state)
print("✓ Relation induction completed")
print(f"  - Current stage: {state.current_stage}")
print(f"  - Logs: {state.logs[-1]}")
print()

# Stage 4: View Synthesis
print("4. Running View Synthesizer...")
state = synthesizer_agent.flow(state)
print("✓ View synthesis completed")
print(f"  - Current stage: {state.current_stage}")
print(f"  - Logs: {state.logs[-1]}")
print()

print("=== Workflow Completed Successfully ===")
print(f"Final state: {state.current_stage}")
print(f"Total logs: {len(state.logs)}")

# Display final results
if state.concept_map:
    print("\n=== Final Concept Map Summary ===")
    print(f"Views: {state.concept_map.get('views', [])}")
    print(f"Nodes: {len(state.concept_map.get('nodes', []))}")
    print(f"Edges: {len(state.concept_map.get('edges', []))}")
    
    # Show first few nodes and edges as examples
    if state.concept_map.get('nodes'):
        print("\nSample nodes:")
        for node in state.concept_map['nodes'][:3]:
            print(f"  - {node.get('label', 'N/A')} (type: {node.get('type', 'N/A')}, significance: {node.get('significance', 'N/A')})")
    
    if state.concept_map.get('edges'):
        print("\nSample edges:")
        for edge in state.concept_map['edges'][:3]:
            print(f"  - {edge.get('source', 'N/A')} -> {edge.get('target', 'N/A')} (relation: {edge.get('relation', 'N/A')}, significance: {edge.get('significance', 'N/A')})")

# === VISUALIZATION SECTION ===
print("\n" + "="*50)
print("CONCEPT MAP VISUALIZATION")
print("="*50)

if state.concept_map:
    # Create visualizations
    print("\nCreating visualizations...")
    results = visualize_workflow_output(state, output_dir="visualizations", base_name="ai_concept_map")
    
    # Also create a simple text visualization for immediate viewing
    visualizer = ConceptMapVisualizer()
    text_visualization = visualizer.visualize_text(state.concept_map)
    print("\n" + text_visualization)
    
    # Save text visualization to file
    os.makedirs("visualizations", exist_ok=True)
    with open("visualizations/ai_concept_map_text.txt", "w") as f:
        f.write(text_visualization)
    
    print(f"\n=== Visualization Files Created ===")
    for format_name, success in results.items():
        if success:
            print(f"✓ {format_name.title()} visualization: visualizations/ai_concept_map_{format_name}.{getattr(results, 'extension', 'txt')}")
        else:
            print(f"✗ {format_name.title()} visualization: Failed or not available")
    
    print(f"\n📁 All visualizations saved to: visualizations/")
    print(f"🌐 Open 'visualizations/ai_concept_map_interactive.html' in your browser for interactive view")
    
else:
    print("❌ No concept map data available for visualization")

print("\n=== Full Workflow State ===")
print(state.to_json())