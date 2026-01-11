import os
import json
import time
import shutil
import uuid
import base64
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from collections import defaultdict

from mimetypes import guess_type

from knowledge_search.core.llm_factory import LLMFactory

from knowledge_search.diagram_reflector import DiagramReflectorAgent
from knowledge_search.playbook_curator import PlaybookCuratorAgent
from knowledge_search.strategy_summarizer import StrategySummarizerAgent
from knowledge_search.guideline_extractor import GuidelineExtractorAgent
from knowledge_search.principle_synthesizer import PrincipleSynthesizerAgent
from workflow import Text2DiagramWorkflow


class DiagramACE:
    def __init__(self, output_dir="./output", max_iterations=3, bfs_width=3,
        rendered_diagram_path="/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/results/rendered_diagram.png",
        snapshot_document_path="/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/results/output_snapshot_with_arrows.json"
        ):

        self.model = LLMFactory.create(
            model="qwen3-vl-plus",
            model_provider="openai",
            base_url="https://apis.iflow.cn/v1/chat/completions",
            api_key="sk-fd1fc506f0ab5d9b30ff3df5b228a544",
        )


        self.generator = Text2DiagramWorkflow(self.model)
        self.reflector = DiagramReflectorAgent(self.model)
        self.curator = PlaybookCuratorAgent(self.model)
        self.summarizer = StrategySummarizerAgent(self.model)
        self.extractor = GuidelineExtractorAgent(self.model)
        self.synthesizer = PrincipleSynthesizerAgent(self.model)

        self.max_iterations = max_iterations
        self.bfs_width = bfs_width
        self.output_dir = output_dir
        self.images_dir = os.path.join(output_dir, "images")
        self.code_dir = os.path.join(output_dir, "code")

        self.rendered_diagram_path = rendered_diagram_path
        self.snapshot_document_path = snapshot_document_path
        
        os.makedirs(self.images_dir, exist_ok=True)
        os.makedirs(self.code_dir, exist_ok=True)
    
    def local_image_to_data_url(self, image_path):
        # Guess the MIME type of the image based on the file extension
        mime_type, _ = guess_type(image_path)
        if mime_type is None:
            mime_type = 'application/octet-stream'  # Default MIME type if none is found

        # Read and encode the image file
        with open(image_path, "rb") as image_file:
            base64_encoded_data = base64.b64encode(image_file.read()).decode('utf-8')

        # Construct the data URL
        return f"data:{mime_type};base64,{base64_encoded_data}"
    
    def initialize_empty_playbook(self) -> str:
        """Initialize an empty playbook with standard sections."""
        return """## STRUCTURE & LAYOUT

## VISUAL STYLING

## SYNTAX & SEMANTICS

## DOMAIN CONVENTIONS"""

    def process_single_sample(self, sample_data: Dict, sample_id: str) -> Tuple[Dict, List[Dict]]:
        """
        返回:
            1. strategy_object: 该样本迭代完成后的总结性 strategy
            2. sample_history_list: 该样本每一次迭代的详细记录 (List)
        """
        text = sample_data['text']
        domain = sample_data['domain']
        d_type = sample_data['diagram_type']
        
        local_playbook = self.initialize_empty_playbook()
        
        sample_history_list = []

        next_global_id = 0
        
        print(f"\n🚀 Processing [{sample_id}]: Iterating {self.max_iterations} times...")

        for i in range(self.max_iterations):

            snapshot_document = self.generator.run(text, local_playbook)
            
            ''''''
            with open(self.snapshot_document_path, 'r', encoding='utf-8') as f:
                snapshot_document = json.load(f)
            
            file_suffix = f"iter_{i}"

            code_path = os.path.join(self.code_dir, f"{sample_id}_{file_suffix}.json")
            with open(code_path, 'w') as f:
                json.dump(snapshot_document, f)
            
            img_path = os.path.join(self.images_dir, f"{sample_id}_{file_suffix}.png")
            shutil.copy(self.rendered_diagram_path, img_path)

            img_url = self.local_image_to_data_url(img_path)
            
            reflection = self.reflector.run(text, domain, d_type, img_url, local_playbook)
            
            current_sample_record = {
                "id": sample_id,
                "iteration": i,
                "tags": {
                    "domain": [domain],
                    "diagram_type": [d_type]
                },
                # "title": f"{d_type} for {domain} (Iter {i})",
                "instruction": text,
                "diagram": {
                    "representation": code_path,
                    "snapshot_ref": img_path
                },
                "evaluation": reflection['evaluation_scores'],
                "feedback": {
                    "LLM_comments": [
                        reflection.get('reasoning', ''),
                    ],
                    "human_comments": []
                }
            }

            sample_history_list.append(current_sample_record)
            
            print(f"   [Iter {i}] Score: {sum(reflection['evaluation_scores'].values())} | Feedback stored.")

            local_playbook, next_global_id = self.curator.run(
                text,
                domain,
                d_type,
                img_url,
                reflection,
                local_playbook,
                next_global_id
            )
        
        summary = self.summarizer.run(text, domain, d_type, local_playbook)

        final_strategy_object = []

        for key, value in summary.items():

            final_strategy_object.append({
                "id": sample_id,
                "tags": {
                    "domain": [domain],
                    "diagram_type": [d_type],
                    "agent": [key]
                },
                "title": value["title"],
                "description": value["description"],
                "content": value["playbook"]
            })
        
        return final_strategy_object, sample_history_list
    
    def extract_guideline(self, experience: Dict) -> Dict:
    
        raw_strategy_list = experience.get("strategy", [])
        
        # --- Step 1: Group by Tags ---
        grouped_data = defaultdict(list)
        
        for entry in raw_strategy_list:
            domains = sorted(entry["tags"].get("domain", []))
            dtypes = sorted(entry["tags"].get("diagram_type", []))
            agents = sorted(entry["tags"].get("agent", []))
            
            
            group_key = (tuple(domains), tuple(dtypes), tuple(agents))
            grouped_data[group_key].append(entry)
        
        # --- Step 2: Iterate and Summarize ---
        guideline_list = []
        
        print(f"Found {len(grouped_data)} unique tag groups to summarize.")
        
        for (domains_tuple, dtypes_tuple, agents_tuple), items in grouped_data.items():
            domain_str = domains_tuple[0] if domains_tuple else "general"
            dtype_str = dtypes_tuple[0] if dtypes_tuple else "general"
            agent_str = agents_tuple[0] if agents_tuple else "general"
            
            print(f"extracting {len(items)} items for [{domain_str} - {dtype_str} - {agent_str}]...")
            
            extracted_result = self.extractor.run(domain_str, dtype_str, items)
            
            # --- Step 3: Construct New Entry ---
            new_entry = {
                "id": f"guide_{domain_str}_{dtype_str}_v1",
                "tags": {
                    "domain": list(domains_tuple),
                    "diagram_type": list(dtypes_tuple),
                    "agent": [agent_str]
                },
                "title": extracted_result.get("title", ""),
                "description": extracted_result.get("description", ""),
                "content": extracted_result.get("content", "")
            }
            
            guideline_list.append(new_entry)
            
        # --- Step 4: Return Final Structure ---
        return {
            "guideline": guideline_list
        }
    
    def synthesize_principle(self, guideline_data: Dict) -> Dict:
        """
        Main logic to synthesize principles globally with process categorization.
        """
        all_guideline_list = guideline_data.get("guideline", [])
        
        if not all_guideline_list:
            print("No guideline entries found to synthesize.")
            return {"principles": [], "guideline": [], "samples": []}

        print(f"Synthesizing Universal Principles from {len(all_guideline_list)} guides...")

        grouped_data = defaultdict(list)

        structured_principles = []

        for entry in all_guideline_list:
            agents = sorted(entry["tags"].get("agent", []))
            
            group_key = (tuple(agents))
            grouped_data[group_key].append(entry)
        
        # --- Step 1: Run Agent ---
        for (agents_tuple), items in grouped_data.items():
            agent_str = agents_tuple[0] if agents_tuple else "general"
            
            print(f"synthesizer {len(items)} guidelines for [{agent_str}]...")
            
            result = self.synthesizer.run(items)
            raw_principles = result.get("principles", [])
        
            # --- Step 2: Structure the Output ---
            
            for idx, p in enumerate(raw_principles):
                p_id = f"principle_global_{len(structured_principles)+1:03d}"

                structured_principle = {
                    "id": p_id,
                    "title": p["title"],
                    "description": p["description"],
                    "content": p["content"],
                    "tags": {
                        "agent": [agent_str]
                    }
                }
                structured_principles.append(structured_principle)

        print(f"Generated {len(structured_principles)} universal principles.")

        # --- Step 3: Return Final Structure ---
        return {
            "principles": structured_principles
        }

    def run(self, input_path: str, samples_output_path: str, strategy_output_path: str, guideline_output_path: str, principle_output_path: str):
        with open(input_path, 'r', encoding='utf-8') as f:
            dataset = json.load(f)
            
        experience = {
            "strategy": [],
            "samples": []
        }
        
        for idx, item in enumerate(dataset["dataset"]):

            for width in range(self.bfs_width):

                s_id = item.get('id') + "_" + str(width)
                
                strategy_obj, history_samples = self.process_single_sample(item, s_id)
                
                experience["strategy"].extend(strategy_obj)
                experience["samples"].extend(history_samples)
            
        with open(samples_output_path, 'w', encoding='utf-8') as f:
            json.dump(experience["samples"], f, indent=4)
        print(f"\nAll iterations saved to {samples_output_path}")

        with open(strategy_output_path, 'w', encoding='utf-8') as f:
            json.dump(experience["strategy"], f, indent=4)
        print(f"\nplaybook saved to {strategy_output_path}")

        guideline = self.extract_guideline(experience)

        with open(guideline_output_path, 'w', encoding='utf-8') as f:
            json.dump(guideline, f, indent=4)
        print(f"\nguideline extracted to {guideline_output_path}")

        principle = self.synthesize_principle(guideline)

        with open(principle_output_path, 'w', encoding='utf-8') as f:
            json.dump(principle, f, indent=4)
        print(f"\principle synthesized to {principle_output_path}")


if __name__ == "__main__":
    
    ace = DiagramACE(output_dir="./results", max_iterations=1, bfs_width=3)
    ace.run(
        "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/knowledge_search/dataset/test_dataset.json", 
        "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/knowledge_search/results/samples.json", 
        "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/knowledge_search/results/strategy.json", 
        "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/knowledge_search/results/guideline.json", 
        "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/knowledge_search/results/principle.json"
    )