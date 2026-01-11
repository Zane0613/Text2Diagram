import os
import dotenv
import json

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

    def run(self, text, playbook):

        state = ParseWorkflowState(
            text=text
        )

        state = self.parser.run(state)

        hierarchy = state.hierarchy

        state = self.styling.run(StylingWorkflowState(hierarchy=hierarchy))

        styling_guide = state.styling_guide

        state = self.layout.run(LayoutWorkflowState(hierarchy=hierarchy, styling_design=styling_guide))
        state = self.render.run(RenderWorkflowState())

        return state.snapshot_document

class TestText2DiagramWorkflow:
    
    def __init__(self, model: BaseChatModel):

        self.layout = LayoutWorkflow(model)
        self.render = RenderWorkflow()

    def run(self, text, playbook):

        hierarchy = "{'root_group': 'G_Root', 'groups': [{'id': 'G_Root', 'label': 'Financial Management System Design', 'level': 0, 'group_relation': 'hierarchical', 'members': [{'ref': 'G_Modeling', 'kind': 'group'}, {'ref': 'G_Features', 'kind': 'group'}, {'ref': 'N6', 'kind': 'node'}, {'ref': 'N5', 'kind': 'node'}]}, {'id': 'G_Modeling', 'label': 'ER Diagram Modeling', 'level': 1, 'group_relation': 'compositional', 'members': [{'ref': 'N2', 'kind': 'node'}, {'ref': 'N1', 'kind': 'node'}]}, {'id': 'G_Features', 'label': 'Functional Features', 'level': 1, 'group_relation': 'parallel', 'members': [{'ref': 'G_Investor', 'kind': 'group'}, {'ref': 'G_Investment', 'kind': 'group'}, {'ref': 'N10', 'kind': 'node'}, {'ref': 'N11', 'kind': 'node'}, {'ref': 'N12', 'kind': 'node'}]}, {'id': 'G_Investor', 'label': 'Investor Management', 'level': 2, 'group_relation': 'compositional', 'members': [{'ref': 'N7', 'kind': 'node'}, {'ref': 'N15', 'kind': 'node'}, {'ref': 'N14', 'kind': 'node'}]}, {'id': 'G_Investment', 'label': 'Investment Management', 'level': 2, 'group_relation': 'compositional', 'members': [{'ref': 'N8', 'kind': 'node'}, {'ref': 'N9', 'kind': 'node'}, {'ref': 'N16', 'kind': 'node'}]}]}"

        styling_guide = "styling_guide"

        state = self.layout.run(LayoutWorkflowState(hierarchy=hierarchy, styling_design=styling_guide))
        state = self.render.run(RenderWorkflowState())

        return state.snapshot_document

if __name__ == "__main__":

    model = LLMFactory.create(
        model="qwen3-vl-plus",
        model_provider="openai",
        base_url="https://apis.iflow.cn/v1/chat/completions",
        api_key="sk-c2eebd118632d54a14489ab3f96886bb",
    )

    text = """Von Neumann Architecture\n\nVon Neumann architecture was first published by John von Neumann in 1945.\n\nHis computer architecture design consists of a Control Unit, Arithmetic and Logic Unit (ALU), Memory Unit, Registers and Inputs/Outputs.\n\nVon Neumann architecture is based on the stored-program computer concept, where instruction data and program data are stored in the same memory.  This design is still used in most computers produced today.\n\nCentral Processing Unit (CPU)\n\nThe Central Processing Unit (CPU) is the electronic circuit responsible for executing the instructions of a computer program.\n\nIt is sometimes referred to as the microprocessor or processor.\n\nThe CPU contains the ALU, CU and a variety of registers.\n\nRegisters are high speed storage areas in the CPU.  All data must be stored in a register before it can be processed.\n\nArithmetic and Logic Unit (ALU)\n\nThe ALU allows arithmetic (add, subtract etc) and logic (AND, OR, NOT etc) operations to be carried out.\n\nControl Unit (CU)\n\nThe control unit controls the operation of the computer’s ALU, memory and input/output devices, telling them how to respond to the program instructions it has just read and interpreted from the memory unit.\n\nThe control unit also provides the timing and control signals required by other computer components.\n\nBuses are the means by which data is transmitted from one part of a computer to another, connecting all major internal components to the CPU and memory.\n\nA standard CPU system bus is comprised of a control bus, data bus and address bus.\n\nMemory Unit\n\nThe memory unit consists of RAM, sometimes referred to as primary or main memory.  Unlike a hard drive (secondary memory), this memory is fast and also directly accessible by the CPU.\n\nRAM is split into partitions.  Each partition consists of an address and its contents (both in binary form).\n\nThe address will uniquely identify every location in the memory.\n\nLoading data from permanent memory (hard drive), into the faster and directly accessible temporary memory (RAM), allows the CPU to operate much quicker.\n\nRelated Theory\n\nCloud Computing\n\nFetch Execute Cycle\n\nInput Devices\n\nMemory and Storage\n\nOutput Devices\n\nStorage Devices\n\nVirtual Memory\n\nRelated Quizzes\n\nFetch Decode Execute Cycle\n\nInput Devices\n\nInput Devices (Crossword)\n\nInput, Output or Storage\n\nOutput Devices\n\nOutput Devices (Crossword)\n\nSign up for Guru News\n\nPopular Downloads\n\nVon Neumann Architecture Cheat Sheet £2.50 Add to basket\n\nVon Neumann Architecture Cheat Sheet"""

    text2diagramworkflow = Text2DiagramWorkflow(model)

    snapshot_document = text2diagramworkflow.run(text)
