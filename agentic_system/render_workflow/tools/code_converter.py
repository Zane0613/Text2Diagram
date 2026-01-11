#!/usr/bin/env python3
"""
Styling JSON to Tldraw Snapshot Converter

Converts simplified element styling JSON from a text file to a complete tldraw snapshot.json format.
This is encapsulated within the TldrawSnapshotConverter class.
"""

import json
import re
import random
import string
from typing import Dict, Any, Tuple
from styling_workflow.state import WorkflowState
from langchain_core.tools import StructuredTool



class StylingDesignConverterAgent:
    """
    A class to convert simplified element styling JSON to a complete tldraw snapshot.
    """

    def __init__(self, styling_file_path: str = "results/styling.txt", output_file_path: str = "results/output_snapshot_python_gen.json"):
        """
        Initializes the converter with input and output file paths.

        Args:
            styling_file_path: Path to the styling.txt file.
            output_file_path: Path for the output JSON snapshot file.
        """
        self.styling_file_path = styling_file_path
        self.output_file_path = output_file_path

    def _generate_random_suffix(self, length: int = 12) -> str:
        """
        Generate a random suffix for shape IDs using base62 characters.

        Args:
            length: The length of the random suffix.

        Returns:
            A random string.
        """
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))

    def _parse_styling_json(self, state: WorkflowState) -> Dict[str, Any]:
        """
        Extract and parse JSON from the styling file between "## Element Styling" markers.

        Returns:
            Parsed JSON dictionary.
        """
        content = state.styling_guide

        pattern = r'## Element Styling.*?```json\s*(\{.*?\})\s*```'
        match = re.search(pattern, content, re.DOTALL)

        if not match:
            raise ValueError(f"Could not find Element Styling JSON in {self.styling_file_path}")

        json_str = match.group(1)
        return json.loads(json_str)

    def _generate_shape_id(self, element_id: str, props: Dict[str, Any]) -> str:
        """
        Generate a unique shape ID from an element ID.

        Args:
            element_id: Original element ID (e.g., "G_AI", "N1").
            props: Props dictionary containing text.

        Returns:
            A complete shape ID.
        """
        random_suffix = self._generate_random_suffix(12)

        if element_id == "G_AI":
            text = props.get("text", "AI Overview")
            text_slug = text.replace(" ", "_")
            return f"shape:root_{text_slug}_{random_suffix}"

        return f"shape:{element_id}_{random_suffix}"

    def _calculate_dimensions(self, text: str, size: str) -> Tuple[float, float]:
        """
        Calculate width and height based on text content and size property.

        Args:
            text: Text content.
            size: Size enum (xs, s, m, l, xl).

        Returns:
            A tuple of (width, height).
        """
        size_to_height = {"xs": 40.0, "s": 50.0, "m": 60.0, "l": 80.0, "xl": 100.0}
        size_multiplier = {"xs": 1.0, "s": 1.1, "m": 1.2, "l": 1.4, "xl": 1.6}

        base_width = len(text) * 8.0 + 40.0
        width = base_width * size_multiplier.get(size, 1.2)
        width = max(100.0, min(500.0, width))
        width = round(width / 10.0) * 10.0
        height = size_to_height.get(size, 60.0)

        return float(width), float(height)

    def _complete_props(self, props: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Complete a props object with missing required fields.
        Extract icon data if present and return it separately.

        Args:
            props: Partial props dictionary.

        Returns:
            A tuple of (completed props dictionary without icon, icon data or None).
        """
        completed = props.copy()

        # Extract icon data if present (will be handled separately)
        icon_data = completed.pop("icon", None)

        completed.setdefault("growY", 0)
        completed.setdefault("url", "")
        completed.setdefault("scale", 1)

        if "w" not in completed or "h" not in completed:
            text = completed.get("text", "")
            size = completed.get("size", "m")
            w, h = self._calculate_dimensions(text, size)
            completed["w"] = w
            completed["h"] = h

        return completed, icon_data

    def _add_missing_shape_fields(self, element_id: str, element_data: Dict[str, Any], index: int) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Add all missing required fields to a shape object.
        Extract icon data if present.

        Args:
            element_id: Original element ID.
            element_data: Element data from styling JSON.
            index: Sequential index for ordering.

        Returns:
            A tuple of (complete shape object, icon data or None).
        """
        props = element_data.get("props", {})
        shape_id = self._generate_shape_id(element_id, props)
        completed_props, icon_data = self._complete_props(props)

        shape = {
            "x": 100.0,
            "y": 100.0 + (index * 100.0),
            "rotation": element_data.get("rotation", 0),
            "isLocked": False,
            "opacity": element_data.get("opacity", 1),
            "meta": {},
            "id": shape_id,
            "type": element_data.get("type", "geo"),
            "props": completed_props,
            "parentId": "page:page",
            "index": f"a{index + 1}",
            "typeName": "shape"
        }

        return shape, icon_data

    def _build_document_structure(self) -> Dict[str, Any]:
        """Build document:document and page:page objects."""
        return {
            "document:document": {
                "gridSize": 10, "name": "", "meta": {},
                "id": "document:document", "typeName": "document"
            },
            "page:page": {
                "meta": {}, "id": "page:page", "name": "Page 1",
                "index": "a1", "typeName": "page"
            }
        }

    def _build_schema(self) -> Dict[str, Any]:
        """Build the schema object with fixed sequences."""
        return {
            "schemaVersion": 2,
            "sequences": {
                "com.tldraw.store": 4,
                "com.tldraw.asset": 1,
                "com.tldraw.document": 2,
                "com.tldraw.page": 1,
                "com.tldraw.shape": 4,
                "com.tldraw.asset.image": 5,
                "com.tldraw.shape.geo": 9,
                "com.tldraw.shape.image": 4
            }
        }

    def _build_session(self) -> Dict[str, Any]:
        """Build the session object."""
        return {
            "version": 0, "currentPageId": "page:page",
            "exportBackground": True, "isFocusMode": False,
            "isDebugMode": False, "isToolLocked": False,
            "isGridMode": False,
            "pageStates": [{
                "pageId": "page:page",
                "camera": {"x": 0, "y": 0, "z": 1},
                "selectedShapeIds": [], "focusedGroupId": None
            }]
        }

    def _generate_asset_id(self, icon_url: str) -> str:
        """
        Generate a unique asset ID for an icon URL.

        Args:
            icon_url: The SVG icon URL.

        Returns:
            A unique asset ID.
        """
        random_suffix = self._generate_random_suffix(20)
        return f"asset:{random_suffix}"

    def _extract_icon_name(self, icon_url: str) -> str:
        """
        Extract the icon name from the URL.

        Args:
            icon_url: The SVG icon URL.

        Returns:
            The icon filename.
        """
        return icon_url.split('/')[-1]

    def _create_asset_object(self, asset_id: str, icon_url: str) -> Dict[str, Any]:
        """
        Create an asset object for an icon.

        Args:
            asset_id: The asset ID.
            icon_url: The SVG icon URL.

        Returns:
            An asset object.
        """
        icon_name = self._extract_icon_name(icon_url)
        return {
            "id": asset_id,
            "type": "image",
            "typeName": "asset",
            "props": {
                "name": icon_name,
                "src": icon_url,
                "w": 48,
                "h": 48,
                "mimeType": "image/svg+xml",
                "isAnimated": False
            },
            "meta": {}
        }

    def _create_image_shape(self, parent_shape: Dict[str, Any], asset_id: str, icon_name: str, index: str) -> Dict[str, Any]:
        """
        Create an image shape for an icon, positioned inside the parent shape.

        Args:
            parent_shape: The parent geo shape containing this icon.
            asset_id: The asset ID to reference.
            icon_name: The icon name for altText.
            index: The index for ordering.

        Returns:
            An image shape object.
        """
        # Calculate position: place icon in the top-left area of the parent shape
        parent_x = parent_shape["x"]
        parent_y = parent_shape["y"]
        parent_w = parent_shape["props"]["w"]
        parent_h = parent_shape["props"]["h"]

        # Position icon at top-left with some padding
        icon_x = parent_x + 10
        icon_y = parent_y + 10

        shape_id = f"shape:{self._generate_random_suffix(20)}"

        return {
            "x": icon_x,
            "y": icon_y,
            "rotation": 0,
            "isLocked": False,
            "opacity": 1,
            "meta": {},
            "id": shape_id,
            "type": "image",
            "props": {
                "w": 48,
                "h": 48,
                "assetId": asset_id,
                "playing": True,
                "url": "",
                "crop": None,
                "flipX": False,
                "flipY": False,
                "altText": icon_name.replace('.svg', '')
            },
            "parentId": "page:page",
            "index": index,
            "typeName": "shape"
        }

    def run(self, state: WorkflowState) -> WorkflowState:
        """
        Main conversion method to generate the tldraw snapshot.
        """
        print(f"Parsing styling JSON from {self.styling_file_path}...")
        styling_data = self._parse_styling_json(state)
        print(f"Found {len(styling_data)} elements")

        store = self._build_document_structure()

        # Track shapes with icons for later processing
        shapes_with_icons = []
        icon_url_to_asset_id = {}  # Map icon URLs to asset IDs for deduplication

        print("Converting elements to shapes...")
        for i, (element_id, element_data) in enumerate(styling_data.items()):
            shape, icon_data = self._add_missing_shape_fields(element_id, element_data, i)
            store[shape["id"]] = shape
            print(f"  Converted {element_id} -> {shape['id']}")

            # If this shape has an icon, store it for later processing
            if icon_data and "src" in icon_data:
                shapes_with_icons.append((shape, icon_data))

        # Process icons: create assets and image shapes
        icon_index_offset = len(styling_data)
        print(f"\nProcessing {len(shapes_with_icons)} icons...")
        for icon_idx, (parent_shape, icon_data) in enumerate(shapes_with_icons):
            icon_url = icon_data["src"]

            # Create or reuse asset for this icon URL
            if icon_url not in icon_url_to_asset_id:
                asset_id = self._generate_asset_id(icon_url)
                asset_obj = self._create_asset_object(asset_id, icon_url)
                store[asset_id] = asset_obj
                icon_url_to_asset_id[icon_url] = asset_id
                print(f"  Created asset {asset_id} for {self._extract_icon_name(icon_url)}")
            else:
                asset_id = icon_url_to_asset_id[icon_url]
                print(f"  Reusing asset {asset_id} for {self._extract_icon_name(icon_url)}")

            # Create image shape for this icon
            icon_name = self._extract_icon_name(icon_url)
            # Generate unique index for image shape (using base62-like encoding)
            image_index = self._generate_random_suffix(6)
            image_shape = self._create_image_shape(parent_shape, asset_id, icon_name, f"b{image_index}")
            store[image_shape["id"]] = image_shape
            print(f"  Created image shape {image_shape['id']} for icon in {parent_shape['id']}")

        snapshot = {
            "document": {"store": store, "schema": self._build_schema()},
            "session": self._build_session()
        }

        print(f"\nWriting output to {self.output_file_path}...")
        with open(self.output_file_path, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)

        total_shapes = len([k for k in store.keys() if k.startswith("shape:")])
        total_assets = len([k for k in store.keys() if k.startswith("asset:")])
        print(f"\nConversion complete!")
        print(f"  - Generated {total_shapes} shapes")
        print(f"  - Generated {total_assets} assets")
        print(f"  - Output written to {self.output_file_path}")

        state.update_stage("codegen", snapshot)

        return state


if __name__ == "__main__":
    
    converter = StylingDesignConverterAgent()
    converter.run()