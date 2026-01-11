import json
import logging
from copy import deepcopy
from typing import Any, Dict, List, Optional

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.state import WorkflowState
from .prompts.icon_adder_prompts import (
    ICON_OUTPUT_SCHEMA,
    icon_adder_system_prompt,
    icon_adder_task_prompt,
)
ICON_BASE_URL = "https://cdn.jsdelivr.net/npm/@material-design-icons/svg/filled/{icon}.svg"

logger = logging.getLogger(__name__)




class IconSelection(BaseModel):
    node_id: str = Field(description="Node identifier within the concept map, e.g., N1")
    icon_name: str = Field(description="Material Icons snake_case name, e.g., 'smart_toy'")


class IconSelectionList(BaseModel):
    selections: List[IconSelection]


class IconAdderAgent(BaseAgent):
    """Agent that assigns Google Material icons to concept hierarchy nodes."""

    def __init__(
        self,
        model: BaseChatModel,
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            model=model,
            system_prompt=icon_adder_system_prompt,
            task_prompt=icon_adder_task_prompt,
            tools=tools,
            **kwargs,
        )
        if model is None:
            raise ValueError("A model instance is required for IconAdderAgent.")

    @staticmethod
    def _extract_node_descriptions(concept_data: Dict[str, Any]) -> List[str]:
        groups = concept_data.get("groups", []) or []
        nodes_to_process: List[str] = []
        for group in groups:
            for member in group.get("members", []) or []:
                if member.get("kind") != "node":
                    continue
                node = member.get("node") or {}
                node_id = node.get("node_id") or member.get("ref")
                if not node_id:
                    continue
                label = node.get("label") or member.get("label") or ""
                node_type = node.get("type") or member.get("type") or ""
                nodes_to_process.append(f"ID: {node_id}, Label: {label}, Type: {node_type}")
        return nodes_to_process

    def _prepare_input_payload(self, concept_data: Dict[str, Any]) -> Dict[str, str]:
        nodes = self._extract_node_descriptions(concept_data)
        if not nodes:
            raise ValueError("No nodes available for icon matching in the concept map.")
        return {
            "nodes": "\n".join(nodes),
            "output_schema": ICON_OUTPUT_SCHEMA,
        }

    @staticmethod
    def _parse_agent_output(agent_output: Any) -> IconSelectionList:
        if isinstance(agent_output, IconSelectionList):
            return agent_output
        if isinstance(agent_output, dict):
            return IconSelectionList.model_validate(agent_output)
        if isinstance(agent_output, str):
            return IconSelectionList.model_validate_json(agent_output)
        raise ValueError("Unable to parse agent output into IconSelectionList.")

    def _generate_icon_map(self, concept_data: Dict[str, Any]) -> Dict[str, str]:
        print("concept_data", concept_data)
        payload = self._prepare_input_payload(concept_data)
        print("Invoking IconAdderAgent with payload:", payload)
        raw_output = self.invoke(payload)
        print("Raw agent output:", raw_output)
        try:
            selections = self._parse_agent_output(raw_output)
        except Exception as exc:  
            logger.error("Failed to parse icon selections: %s", exc)
            raise
        return {item.node_id: item.icon_name for item in selections.selections}

    def add_svg_to_concepts(
        self,
        concept_data: Dict[str, Any],
        *,
        icon_map: Optional[Dict[str, str]] = None,
        in_place: bool = False,
    ) -> Dict[str, Any]:
        if icon_map is None:
            icon_map = self._generate_icon_map(concept_data)

        data = concept_data if in_place else deepcopy(concept_data)
        updated = 0
        for group in data.get("groups", []) or []:
            for member in group.get("members", []) or []:
                node = member.get("node")
                if not node:
                    continue
                node_id = node.get("node_id")
                if not node_id:
                    continue
                icon_name = icon_map.get(node_id)
                if not icon_name:
                    continue
                node["svg"] = ICON_BASE_URL.format(icon=icon_name)
                updated += 1

        logger.info("IconAdderAgent applied %d icon assignments.", updated)
        return data

    def run(
        self,
        concept_json: Dict[str, Any],
        *,
        icon_map: Optional[Dict[str, str]] = None,
        output_path: Optional[str] = None,
        in_place: bool = False,
    ) -> Dict[str, Any]:
        enriched = self.add_svg_to_concepts(
            concept_json,
            icon_map=icon_map,
            in_place=in_place,
        )

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(enriched, f, ensure_ascii=False, indent=2)

        return enriched


def test_icon_adder_agent():
    """测试 IconAdderAgent 功能"""
    import os
    import sys
    from pathlib import Path

    # 添加项目根目录到路径
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from agentic_system.styling_workflow.tools.llm_factory import StylingLLMFactory

    print("=" * 80)
    print("IconAdderAgent 功能测试")
    print("=" * 80)

    print("\n【功能说明】")
    print("IconAdderAgent 负责为概念层次结构中的每个节点分配合适的 Material Design 图标")
    print("- 输入：concept_hierarchy.json (概念层次结构，不带图标)")
    print("- 处理：分析节点的 label 和 type，调用 LLM 为每个节点选择合适的图标")
    print("- 输出：concept_hierarchy_svg.json (概念层次结构，带图标 URL)")

    # 1. 创建 LLM
    print("\n" + "=" * 80)
    print("[步骤 1/6] 创建 LLM 实例")
    print("=" * 80)
    llm = StylingLLMFactory.create_default()
    print("✓ LLM 创建成功")
    print(f"  - 模型: {StylingLLMFactory.DEFAULT_MODEL}")
    print(f"  - API 端点: {StylingLLMFactory.DEFAULT_BASE_URL}")
    print(f"  - 提供商: Google Gemini 3")

    # 2. 加载测试数据
    print("\n" + "=" * 80)
    print("[步骤 2/6] 加载输入数据")
    print("=" * 80)
    concept_hierarchy_path = "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/temp/results/hierarchy.json"

    if not os.path.exists(concept_hierarchy_path):
        print(f"❌ 测试数据文件不存在: {concept_hierarchy_path}")
        print("请先运行 parse_workflow 生成 concept_hierarchy.json")
        return

    with open(concept_hierarchy_path, "r", encoding="utf-8") as f:
        example_concept = json.load(f)

    print(f"✓ 成功加载输入文件: {concept_hierarchy_path}")
    print(f"  - 组数量: {len(example_concept.get('groups', []))}")

    # 统计输入节点
    input_node_count = 0
    input_nodes_without_svg = 0
    for group in example_concept.get("groups", []):
        for member in group.get("members", []):
            if member.get("kind") == "node":
                input_node_count += 1
                node = member.get("node", {})
                if "svg" not in node:
                    input_nodes_without_svg += 1

    print(f"  - 总节点数: {input_node_count}")
    print(f"  - 不含图标的节点数: {input_nodes_without_svg}")

    # 3. 创建 Agent
    print("\n" + "=" * 80)
    print("[步骤 3/6] 创建 IconAdderAgent")
    print("=" * 80)
    agent = IconAdderAgent(model=llm)
    print("✓ Agent 创建成功")
    print("  - Agent 类型: IconAdderAgent")
    print("  - 使用 LLM: 是")
    print("  - 图标源: Google Material Design Icons (CDN)")

    # 4. 运行 Agent
    print("\n" + "=" * 80)
    print("[步骤 4/6] 运行 Agent 执行图标分配")
    print("=" * 80)
    print("正在分析节点并分配图标...")
    print("(这可能需要几秒钟，请稍候...)")

    output_path = "results/concept_hierarchy_svg.json"
    enriched_concept = agent.run(
        example_concept,
        output_path=output_path
    )
    print(f"\n✓ Agent 执行完成")

    # 5. 显示结果统计
    print("\n" + "=" * 80)
    print("[步骤 5/6] 输出结果统计")
    print("=" * 80)

    output_icon_count = 0
    output_nodes = []
    for group in enriched_concept.get("groups", []):
        for member in group.get("members", []):
            node = member.get("node")
            if node and "svg" in node:
                output_icon_count += 1
                output_nodes.append({
                    'id': node.get('node_id'),
                    'label': node.get('label'),
                    'svg': node.get('svg')
                })

    print(f"✓ 输出文件已生成: {output_path}")
    print(f"  - 总节点数: {input_node_count}")
    print(f"  - 成功添加图标的节点数: {output_icon_count}")
    print(f"  - 覆盖率: {output_icon_count}/{input_node_count} ({100*output_icon_count/input_node_count if input_node_count > 0 else 0:.1f}%)")

    # 6. 显示部分结果示例
    print("\n" + "=" * 80)
    print("[步骤 6/6] 输出示例展示")
    print("=" * 80)
    print("\n【前5个节点的图标分配结果】")
    for i, node_info in enumerate(output_nodes[:5]):
        print(f"\n  节点 {i+1}:")
        print(f"    - ID: {node_info['id']}")
        print(f"    - 标签: {node_info['label']}")
        print(f"    - 图标: {node_info['svg']}")

    print("\n" + "=" * 80)
    print("【测试总结】")
    print("=" * 80)
    print("✅ IconAdderAgent 测试完成!")
    print(f"\n功能验证:")
    print(f"  ✓ 输入: concept_hierarchy.json ({input_node_count} 个节点)")
    print(f"  ✓ 处理: 使用 LLM 分析并分配 Material Icons")
    print(f"  ✓ 输出: concept_hierarchy_svg.json (添加了 {output_icon_count} 个图标)")
    print(f"\n下一步: 运行 StylingDesignerAgent 生成视觉样式")
    print("=" * 80)


if __name__ == "__main__":
    # python -m agentic_system.styling_workflow.icon_adder
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_icon_adder_agent()