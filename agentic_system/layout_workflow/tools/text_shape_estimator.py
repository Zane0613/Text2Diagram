import json
import os
import tempfile
import subprocess
import atexit
from copy import deepcopy
from typing import Dict, Any, List, Optional
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, ConfigDict
from functools import partial

def estimate_text_width(text: str, font_path: str, font_size: int) -> float:
    """
    Predicts the rendered width of a text string for a given local font file.
    Supports .ttf, .otf, and .woff2 font formats.

    Args:
        text (str): The text string to measure.
        font_path (str): The local path to the font file (e.g., './fonts/Sanchez.woff2').
        font_size (int): The font size in points.

    Returns:
        float: The rendered width of the text in pixels.
        
    Raises:
        FileNotFoundError: If the specified font file does not exist.
        Exception: If the font format is unsupported or fails to process.
    """
    if not os.path.exists(font_path):
        raise FileNotFoundError(f"Font file not found at: {font_path}")

    font_to_load = font_path
    temp_font_file = None

    try:
        # For woff2 files, convert to a temporary ttf file first using fontTools
        if font_path.lower().endswith('.woff2'):
            with tempfile.NamedTemporaryFile(suffix=".ttf", delete=False) as temp_f:
                temp_font_file = temp_f.name
            
            font = TTFont(font_path)
            font.save(temp_font_file)
            font_to_load = temp_font_file

        # Load the font file (original or converted ttf) using Pillow
        font = ImageFont.truetype(font_to_load, size=font_size)
        
        # Use a dummy drawing context to get the text bounding box
        dummy_draw = ImageDraw.Draw(Image.new('RGB', (0, 0)))
        
        # textbbox returns a 4-tuple (left, top, right, bottom)
        left, _, right, _ = dummy_draw.textbbox((0, 0), text, font=font)
        
        return right - left

    finally:
        # Clean up the temporary ttf file if it was created
        if temp_font_file and os.path.exists(temp_font_file):
            os.remove(temp_font_file)

class TextWidthEstimator:
    _instance = None
    _process = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TextWidthEstimator, cls).__new__(cls)
            cls._instance._start_process()
        return cls._instance

    def _start_process(self):
        print(f"[TextWidthEstimator] Starting Node.js process...")
        self._process = subprocess.Popen(
            ['node', 'agentic_system/layout_workflow/utils/text_width_estimate_server.js'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=None,
            encoding='utf-8',
            bufsize=1
        )
        self.task_id = 0
        atexit.register(self.close)

    def run(self, task: dict) -> float:
        if self._process is None or self._process.poll() is not None:
            self._start_process()

        size_dict = {"s": 24, "m": 32, "l": 48, "xl": 60}
        self.task_id += 1

        payload = {
            "id": self.task_id,
            "text": task["text"],
            "fontSize": size_dict.get(task["size"], 24) * task.get("scale", 1.0),
            "font": task["font"]
        }

        try:
            self._process.stdin.write(json.dumps(payload) + "\n")
            self._process.stdin.flush()
            
            response_line = self._process.stdout.readline()
            if response_line:
                response = json.loads(response_line)
                if response.get("status") == "error":
                    return 0.0
                return float(response["width"])
        except Exception as e:
            print(f"[TextWidthEstimator] Error: {e}")
            return 0.0
        return 0.0

    def close(self):
        if self._process and self._process.poll() is None:
            try:
                self._process.stdin.write(json.dumps({"command": "exit"}) + "\n")
                self._process.stdin.flush()
                self._process.wait(timeout=1)
            except:
                if self._process:
                    self._process.kill()
            print("[TextWidthEstimator] Node.js process closed.")
            self._process = None


def predict_text_shape(text: str, font: str, size: str, scale: float = 1.0, text_width_estimator: TextWidthEstimator = None) -> Dict[str, Any]:
    """
    Calculates the width and height of the text, including padding.
    """
    if text_width_estimator is None:
        text_width_estimator = TextWidthEstimator()

    size_dict = {"s": 24, "m": 32, "l": 48, "xl": 60}
    h = size_dict.get(size, 32) * scale

    '''
    font_map = {
        "mono": "/IBMPlexMono-Medium.woff2",
        "sans": "/IBMPlexSans-Medium.woff2",
        "serif": "/IBMPlexSerif-Medium.woff2",
        "draw": "/Shantell_Sans-Informal_Regular.woff2",
    }
    font_root = "resources/fonts"
    font_path = font_root + font_map.get(font, font_map["sans"])
    w = estimate_text_width(text, font_path, size_dict[size] * scale * 0.75) * 1.03 # Image Draw
    '''

    w = text_width_estimator.run({"text": text, "font": font, "size": size, "scale": scale}) * 1.03

    w_padding_dict = {"s": 32, "m": 30, "l": 22, "xl": 20}
    h_padding_dict = {"s": 32.3, "m": 29.7, "l": 19.1, "xl": 15.2}
    
    w_padding = w_padding_dict.get(size, 30)
    h_padding = h_padding_dict.get(size, 30)

    return {"h": h + h_padding, "w": w + w_padding}


class TextShapeEstimatorToolInput(BaseModel):
    text: str = None
    font: str = "draw"
    size: str = "s"
    scale: float = 1.0

_global_estimator = TextWidthEstimator()
_bound_func = partial(predict_text_shape, text_width_estimator=_global_estimator)

text_shape_estimator = StructuredTool.from_function(
    func=_bound_func,
    name="text_shape_estimator",
    description="Estimate rendered height and width for input text.",
    args_schema=TextShapeEstimatorToolInput,
)

if __name__ == "__main__":
    # python -m agentic_system.layout_workflow.tools.text_shape_estimator

    result = text_shape_estimator.invoke({
        "text": "What is love?",
        "font": "draw",
        "size": "s",
        "scale": 1.0
    })

    print(
        f"Text shape is {result} "
    )
