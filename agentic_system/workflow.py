import os
import dotenv
import json
import shutil
import argparse

from langchain_core.language_models import BaseChatModel

from agentic_system.parse_workflow.state import WorkflowState as ParseWorkflowState
from agentic_system.parse_workflow.workflow import ParseWorkflow
from agentic_system.parse_workflow.workflow_one import ParseWorkflowOne
from agentic_system.layout_workflow.state import WorkflowState as LayoutWorkflowState
from agentic_system.layout_workflow.workflow import LayoutWorkflow
from agentic_system.styling_workflow.state import WorkflowState as StylingWorkflowState
from agentic_system.styling_workflow.workflow import StylingWorkflow
from agentic_system.render_workflow.state import WorkflowState as RenderWorkflowState
from agentic_system.render_workflow.workflow import RenderWorkflow

from core.llm_factory import LLMFactory

dotenv.load_dotenv()

class Text2DiagramWorkflow:

    def __init__(self, model: BaseChatModel):

        self.parser = ParseWorkflowOne(model)
        self.styling = StylingWorkflow(model)
        self.layout = LayoutWorkflow(model)
        self.render = RenderWorkflow()

    def run(self, text, playbook, model_name):

        base_path = "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/temp/results/" + model_name

        if not model_name == "":
            os.makedirs(base_path, exist_ok=True)

        state = ParseWorkflowState(text=text)

        state = self.parser.run(state) # concept_nodes, concept_edges, hierarchy

        if model_name == "":

            with open(base_path+'concept_nodes.json', 'w', encoding='utf-8') as f:
                json.dump(state.concept_nodes, f, ensure_ascii=False, indent=4)

            with open(base_path+'concept_edges.json', 'w', encoding='utf-8') as f:
                json.dump(state.concept_edges, f, ensure_ascii=False, indent=4)
            
            with open(base_path+'hierarchy.json', 'w', encoding='utf-8') as f:
                json.dump(state.hierarchy, f, ensure_ascii=False, indent=4)

        hierarchy = state.hierarchy

        state = self.styling.run(StylingWorkflowState(hierarchy=hierarchy)) # hierarchy->updated_hierarchy(add icon), styling_guide

        if model_name == "":

            with open(base_path+'hierarchy_iconed.json', 'w', encoding='utf-8') as f:
                json.dump(state.hierarchy, f, ensure_ascii=False, indent=4)
            
            with open(base_path+'styling_guide.json', 'w', encoding='utf-8') as f:
                json.dump(state.styling_guide, f, ensure_ascii=False, indent=4)

        styling_guide = state.styling_guide

        state = self.layout.run(LayoutWorkflowState(hierarchy=hierarchy, styling_design=styling_guide))

        generated_path = "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/results/"

        if model_name == "":

            shutil.copy(generated_path + "output_styling.json", base_path + "styling_shaped.json")
            shutil.copy(generated_path + "output_styling_layouted.json", base_path + "styling_shaped_layouted.json")
            shutil.copy(generated_path + "output_snapshot.json", base_path + "output_snapshot.json")
            shutil.copy(generated_path + "output_snapshot_with_arrows.json", base_path + "output_snapshot_with_arrows.json")
        
        state = self.render.run(RenderWorkflowState())

        shutil.copy(generated_path + "rendered_diagram.png", base_path + "rendered_diagram.png")

        return state.snapshot_document


if __name__ == "__main__":

    model_list = ["qwen3-vl-plus", "qwen3-max", "kimi-k2-0905", "glm-4.6", "deepseek-v3.2", "deepseek-r1", "qwen3-235b-a22b-thinking-2507"]

    parser = argparse.ArgumentParser()
    parser.add_argument('--text', default='Von Neumann Architecture\n\nVon Neumann architecture was first published by John von Neumann in 1945.\n\nHis computer architecture design consists of a Control Unit, Arithmetic and Logic Unit (ALU), Memory Unit, Registers and Inputs/Outputs.\n\nVon Neumann architecture is based on the stored-program computer concept, where instruction data and program data are stored in the same memory.  This design is still used in most computers produced today.\n\nCentral Processing Unit (CPU)\n\nThe Central Processing Unit (CPU) is the electronic circuit responsible for executing the instructions of a computer program.\n\nIt is sometimes referred to as the microprocessor or processor.\n\nThe CPU contains the ALU, CU and a variety of registers.\n\nRegisters are high speed storage areas in the CPU.  All data must be stored in a register before it can be processed.\n\nArithmetic and Logic Unit (ALU)\n\nThe ALU allows arithmetic (add, subtract etc) and logic (AND, OR, NOT etc) operations to be carried out.\n\nControl Unit (CU)\n\nThe control unit controls the operation of the computer’s ALU, memory and input/output devices, telling them how to respond to the program instructions it has just read and interpreted from the memory unit.\n\nThe control unit also provides the timing and control signals required by other computer components.\n\nBuses are the means by which data is transmitted from one part of a computer to another, connecting all major internal components to the CPU and memory.\n\nA standard CPU system bus is comprised of a control bus, data bus and address bus.\n\nMemory Unit\n\nThe memory unit consists of RAM, sometimes referred to as primary or main memory.  Unlike a hard drive (secondary memory), this memory is fast and also directly accessible by the CPU.\n\nRAM is split into partitions.  Each partition consists of an address and its contents (both in binary form).\n\nThe address will uniquely identify every location in the memory.\n\nLoading data from permanent memory (hard drive), into the faster and directly accessible temporary memory (RAM), allows the CPU to operate much quicker.\n\nRelated Theory\n\nCloud Computing\n\nFetch Execute Cycle\n\nInput Devices\n\nMemory and Storage\n\nOutput Devices\n\nStorage Devices\n\nVirtual Memory\n\nRelated Quizzes\n\nFetch Decode Execute Cycle\n\nInput Devices\n\nInput Devices (Crossword)\n\nInput, Output or Storage\n\nOutput Devices\n\nOutput Devices (Crossword)\n\nSign up for Guru News\n\nPopular Downloads\n\nVon Neumann Architecture Cheat Sheet £2.50 Add to basket\n\nVon Neumann Architecture Cheat Sheet')
    parser.add_argument('--temporal', action='store_true')

    args = parser.parse_args()

    if args.temporal:

        model = LLMFactory.create(
            model="qwen3-vl-plus",
            model_provider="openai",
            base_url="https://apis.iflow.cn/v1/chat/completions",
            api_key="sk-198295e6084e04d23d42948e8e73db30",
        )

        text2diagramworkflow = Text2DiagramWorkflow(model)

        snapshot_document = text2diagramworkflow.run(args.text, "", "")
    
    else:

        for model_name in model_list:

            print("="*60)
            print("test model:", model_name)
            print("="*60)
        
            model = LLMFactory.create(
                model=model_name,
                model_provider="openai",
                base_url="https://apis.iflow.cn/v1/chat/completions",
                api_key="sk-198295e6084e04d23d42948e8e73db30",
            )

            text2diagramworkflow = Text2DiagramWorkflow(model)

            snapshot_document = text2diagramworkflow.run(args.text, "", model_name + "/")
