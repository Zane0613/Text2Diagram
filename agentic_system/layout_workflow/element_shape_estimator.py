import re
import json
import math
import os
import tempfile
from typing import List, Dict, Any, Optional, Tuple
from langchain_core.language_models import BaseChatModel
from collections import defaultdict

from core.base_agent import BaseAgent
from core.llm_factory import LLMFactory
from agentic_system.layout_workflow.state import WorkflowState
from agentic_system.layout_workflow.tools.text_shape_estimator import text_shape_estimator


class ElementShapeEstimatorAgent(BaseAgent):

    def __init__(self, model: BaseChatModel, **kwargs) -> None:
        super().__init__(
            model=model, 
            system_prompt="You are an AI assistant.",
            tools=None, 
            **kwargs
        )

    def _wh_predict(self, state: WorkflowState) -> WorkflowState:
        """
        First pass: Predict initial width and height for all text and geo shapes.
        """
        styling_design = state.styling_design

        for key, value in styling_design.items():
            if value.get("type") in ("geo", "text"):
                props = value["props"]
                wh = text_shape_estimator.invoke({
                    "text": props["text"],
                    "font": props["font"],
                    "size": props["size"],
                    "scale": 1.0
                })
                styling_design[key]["props"]["w"] = wh["w"]
                if value["type"] == "geo":
                    styling_design[key]["props"]["h"] = wh["h"]
        
        state.update_stage("shape", styling_design)
        return state

    def _prepare_label_wh_map(self, styling_design: Dict[str, Any]) -> Tuple[defaultdict, float]:
        """
        Builds a mapping from text labels to their properties and calculates the max word width.
        """
        label_wh_map = defaultdict(dict)
        max_word_width = 0

        for key, value in styling_design.items():
            if value.get("type") in ("geo", "text"):
                props = value["props"]
                text = key # props["text"]
                
                words = text.split()
                for word in words:
                    word_wh = text_shape_estimator.invoke({
                        "text": word,
                        "font": props["font"],
                        "size": props["size"],
                        "scale": 1.0
                    })
                    max_word_width = max(max_word_width, word_wh["w"])
                
                label_wh_map[text]["id"] = key
                label_wh_map[text]["type"] = value["type"]
                label_wh_map[text]["w"] = props["w"]
                if value["type"] == "geo":
                    label_wh_map[text]["h"] = props["h"]
        
        return label_wh_map, max_word_width

    def _calculate_restricted_width(self, state: WorkflowState, label_wh_map: defaultdict, max_word_width: float) -> float:
        """
        Determines the restricted group width based on a configured metric.
        """
        group_widths = []
        for group in state.hierarchy["groups"]:
            max_w = 0
            for member in group["members"]:
                label = member.get("ref")
                max_w = max(label_wh_map[label].get("w", 0), max_w)
            
            if group["members"] and group["members"][0].get("kind") == "node":
                group_widths.append(max_w)
        
        if not group_widths:
            return max_word_width

        group_widths.sort()
        restricted_width = group_widths[-1]

        if state.newline_metric == "median" and group_widths:
            restricted_width = group_widths[len(group_widths) // 2]
        elif state.newline_metric == "ratio" and group_widths:
            restricted_width = group_widths[0] / 0.618
        elif state.newline_metric == "tail" and group_widths:
            restricted_width = group_widths[math.floor(len(group_widths) * 0.618)]
        
        return max(restricted_width, max_word_width)

    def _apply_text_wrapping(self, text: str, max_w: float, key: str, value: Dict, state: WorkflowState) -> str:
        """
        Wraps text to fit within max_w and adds padding for icons.
        """
        space_size_dict = {
            "draw": {"s": 7, "m": 9.3, "l": 14, "xl": 17.5},
            "sans": {"s": 5, "m": 6.65, "l": 10, "xl": 12.5},
            "serif": {"s": 5, "m": 6.65, "l": 10, "xl": 12.5},
            "mono": {"s": 11, "m": 14.65, "l": 22, "xl": 27.5}
        }
        icon_size_dict = {"s": 36, "m": 48, "l": 58, "xl": 65.2}
        
        props = value["props"]
        font, size, scale = props["font"], props["size"], 1.0

        icon = state.styling_design.get(f"{key}_icon")
        icon_width = 0
        if icon:
            icon_width = icon_size_dict[icon["size"]] + 10 # icon padding

        space_width = space_size_dict[font][size] * scale
        space_num_for_icon = math.ceil(icon_width / space_width) if space_width > 0 else 0
        
        words = text.split()
        wrapped_lines = []
        current_line = ""

        for word in words:
            test_line = f"{current_line} {word}".strip()
            line_width = text_shape_estimator.invoke({
                "text": test_line,
                "font": font,
                "size": size,
                "scale": scale
            })["w"]
            
            if line_width > max_w and current_line:
                wrapped_lines.append(current_line)
                current_line = word
            else:
                current_line = test_line
        
        if current_line:
            wrapped_lines.append(current_line)

        padded_lines = []
        for line in wrapped_lines:
            if state.icon_location == "left":
                padded_lines.append(" " * space_num_for_icon + line)
            elif state.icon_location == "right":
                 padded_lines.append(line + " " * space_num_for_icon)
            else:
                padded_lines.append(line)
                
        return "\n".join(padded_lines)

    def _update_element_properties(
        self, key: str, value: Dict, max_w: float, max_w_icon: float, state: WorkflowState
    ) -> WorkflowState:
        """
        Updates the properties (w, h, text, icon position) of a single element.
        """
        icon_size_dict = {"s": 36, "m": 48, "l": 58, "xl": 65.2}

        styling_design = state.styling_design
        props = value["props"]
        
        if value["type"] == "geo":
            h_size_dict = {"s": 24, "m": 32, "l": 48, "xl": 60}
            num_lines = math.ceil(props["w"] / max_w)
            if num_lines > 1:
                line_height = h_size_dict.get(props["size"], 32)
                props["h"] += line_height * (num_lines - 1)

            icon = styling_design.get(f"{key}_icon")
            if icon:
                icon_height = icon_size_dict[icon["size"]] + 20 # icon padding
                props["h"] = max(props["h"], icon_height)
                props["text"] = self._apply_text_wrapping(props["text"], max_w, key, value, state)

                styling_design[f"{key}_icon"]["props"] = {}
                styling_design[f"{key}_icon"]["props"]["w"] = icon_size_dict[icon["size"]]
                styling_design[f"{key}_icon"]["props"]["h"] = icon_size_dict[icon["size"]]

        props["w"] = max_w + max_w_icon
        styling_design[key]["props"] = props
        
        state.update_stage("shape", styling_design)
        return state

    def _process_groups_and_update_elements(self, state: WorkflowState, label_wh_map: defaultdict, restricted_width: float) -> Tuple[float, float]:
        """
        Processes each group to align member widths and handle text wrapping.
        """
        styling_design = state.styling_design
        max_w_node, max_w_group = 0, 0

        icon_size_dict = {"s": 36, "m": 48, "l": 58, "xl": 65.2}
        
        for group in state.hierarchy["groups"]:
            max_w_text, max_w_icon = 0, 0
            
            for member in group["members"]:
                label = member.get("ref")
                max_w_text = max(label_wh_map[label].get("w", 0), max_w_text)
                
                member_id = label_wh_map[label].get("id")
                icon = styling_design.get(f"{member_id}_icon")
                if icon:
                    icon_width = icon_size_dict[icon["size"]] + 10 # icon padding
                    max_w_icon = max(icon_width, max_w_icon)
            
            is_node_group = group["members"] and group["members"][0].get("kind") == "node"
            if is_node_group and restricted_width < max_w_text:
                max_w_text = restricted_width

            if is_node_group:
                max_w_node = max(max_w_node, max_w_icon + max_w_text)
            else:
                max_w_group = max(max_w_group, max_w_icon + max_w_text)

            for member in group["members"]:
                label = member.get("ref")
                for key, value in styling_design.items():
                    # if value.get("props", {}).get("text") == label:
                    if key == label:
                        # print("upd:", key, value, max_w_text, max_w_icon)
                        self._update_element_properties(key, value, max_w_text, max_w_icon, state)

        return max_w_node, max_w_group
    
    def _ensure_group_width_is_dominant(self, state: WorkflowState, max_w_node: float, max_w_group: float) -> Dict[str, Any]:
        """
        Ensures group labels are wider than the widest node to maintain visual hierarchy.
        """
        styling_design = state.styling_design
        
        for group in state.hierarchy["groups"]:
            for member in group["members"]:
                if member.get("kind") == "group":
                    label = member.get("ref")
                    for key, value in styling_design.items():
                        if key == label:
                            styling_design[key]["props"]["w"] = max(max_w_group, max_w_node * 1.1)
        
        return styling_design

    def _wh_grouping(self, state: WorkflowState) -> WorkflowState:
        """
        Second pass: Adjusts w/h based on group alignment, text wrapping, and icons.
        """
        label_wh_map, max_word_width = self._prepare_label_wh_map(state.styling_design)
        
        restricted_group_width = self._calculate_restricted_width(state, label_wh_map, max_word_width)

        max_w_node, max_w_group = self._process_groups_and_update_elements(
            state, label_wh_map, restricted_group_width
        )
        
        styling_design = self._ensure_group_width_is_dominant(state, max_w_node, max_w_group)

        state.update_stage("shape", styling_design)
        return state
    
    def _insert_icon(self, state: WorkflowState) -> WorkflowState:

        styling_design = state.styling_design

        set_x = 100
        set_y = 100
        
        for key, value in styling_design.items():

            styling_design[key]["x"] = set_x
            styling_design[key]["y"] = set_y

            icon = styling_design.get(f"{key}_icon")

            if icon:

                styling_design[f"{key}_icon"]["y"] = value["y"] + value["props"]["h"] / 2 - styling_design[f"{key}_icon"]["props"]["h"] / 2

                w_padding_dict = {"s": 32, "m": 30, "l": 22, "xl": 20}

                if state.icon_location == "left":
                    styling_design[f"{key}_icon"]["x"] = value["x"] + w_padding_dict[value["props"]["size"]] / 2
                elif state.icon_location == "right":
                    styling_design[f"{key}_icon"]["x"] = value["x"] + value["props"]["w"] - w_padding_dict[value["props"]["size"]] / 2 - styling_design[f"{key}_icon"]["props"]["w"]

            set_y += 50
        
        state.update_stage("shape", styling_design)
        return state 

    def run(self, state: WorkflowState) -> WorkflowState:
        state.styling_design = {k.removeprefix("frame_"): v for k, v in state.styling_design.items()}
        # print(state.hierarchy)
        # print(state.styling_design)
        state = self._wh_predict(state)
        state = self._wh_grouping(state)
        state = self._insert_icon(state)
        # print(state.styling_design)
        return state


if __name__ == "__main__":
    # python -m agentic_system.layout_workflow.element_shape_estimator
    
    model = LLMFactory.create(
        model="glm-4.6",
        model_provider="openai",
        base_url="https://apis.iflow.cn/v1/chat/completions",
        api_key=os.getenv("IFLOW_API_KEY"),
    )
    predictor = ElementShapeEstimatorAgent(model)

    with open("results/tmp_concept_hierarchy.json", 'r', encoding='utf-8') as f:
        hierarchy = json.load(f)
        
    with open("results/styling.json", 'r', encoding='utf-8') as f:
        styling_design = json.load(f)

    tmp_workflowstate = WorkflowState(
        hierarchy = hierarchy,
        styling_design = styling_design,
        icon_location = "left",
        newline_metric = "median"
    )
  
    wh_prediction = predictor.run(tmp_workflowstate)

    with open("results/output_styling.json", 'w', encoding='utf-8') as f:
        json.dump(wh_prediction.styling_design, f, ensure_ascii=False, indent=4)
