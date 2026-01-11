# -*- coding: utf-8 -*-
"""
Code Tool - Convert styling.json to Tldraw snapshot format

Pure Python logic implementation (no LLM calls)
"""

import json
import hashlib
from typing import Any, Dict, List, Tuple
from pathlib import Path


class StylingToTldrawConverter:
    """Convert styling.json (with positions) to TLDraw snapshot format."""

    SIZE_DICT = {
        "s": 36,
        "m": 48,
        "l": 58,
        "xl": 65.2,
    }

    DEFAULT_X = 500
    DEFAULT_Y = 200
    DEFAULT_SPACING_X = 400
    DEFAULT_SPACING_Y = 150

    def __init__(self, styling_json_path: str = "results/output_styling_layouted.json"):
        self.styling_json_path = styling_json_path
        self.styling_data: Dict[str, Any] | None = None
        self.store: Dict[str, Any] = {}
        self.asset_counter = 0
        self.shape_counter = 0
        self.index_counter = 1

    def load_styling_data(self) -> Dict[str, Any]:
        with open(self.styling_json_path, "r", encoding="utf-8") as f:
            self.styling_data = json.load(f)
        return self.styling_data

    def _generate_asset_id(self, icon_url: str) -> str:
        hash_obj = hashlib.md5(icon_url.encode())
        hash_hex = hash_obj.hexdigest()[:20]
        return f"asset:{hash_hex}"

    def _generate_shape_id(self, element_id: str) -> str:
        return f"shape:{element_id}"

    def _generate_index(self) -> str:
        index = f"a{self.index_counter}"
        self.index_counter += 1
        return index

    def _create_asset_entry(self, icon_data: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        icon_url = icon_data["src"]
        icon_size = icon_data.get("size", "m")
        icon_dimension = self.SIZE_DICT.get(icon_size, 48)
        asset_id = self._generate_asset_id(icon_url)
        icon_name = icon_url.split("/")[-1]
        asset_entry = {
            "id": asset_id,
            "type": "image",
            "typeName": "asset",
            "props": {
                "name": icon_name,
                "src": icon_url,
                "w": icon_dimension,
                "h": icon_dimension,
                "mimeType": "image/svg+xml",
                "isAnimated": False,
            },
            "meta": {},
        }
        return asset_id, asset_entry

    def _create_geo_shape(
        self,
        element_id: str,
        element_data: Dict[str, Any],
        parent_id: str = "page:page",
    ) -> Tuple[str, Dict[str, Any]]:
        shape_id = f"shape:{element_id}"
        props = element_data.get("props", {})
        x = element_data.get("x", self.DEFAULT_X)
        y = element_data.get("y", self.DEFAULT_Y)
        w = props.get("w", 186)
        h = props.get("h", 61.7)
        shape_entry = {
            "x": x,
            "y": y,
            "rotation": element_data.get("rotation", 0),
            "isLocked": False,
            "opacity": element_data.get("opacity", 1),
            "meta": {},
            "id": shape_id,
            "type": "geo",
            "props": {
                "w": w,
                "h": h,
                "geo": props.get("geo", "rectangle"),
                "color": props.get("color", "black"),
                "labelColor": props.get("labelColor", "black"),
                "fill": props.get("fill", "none"),
                "dash": props.get("dash", "draw"),
                "size": props.get("size", "m"),
                "font": props.get("font", "draw"),
                "text": props.get("text", ""),
                "align": props.get("align", "middle"),
                "verticalAlign": props.get("verticalAlign", "middle"),
                "growY": 0,
                "url": "",
                "scale": 1,
            },
            "parentId": parent_id,
            "index": self._generate_index(),
            "typeName": "shape",
        }
        return shape_id, shape_entry

    def _create_image_shape(
        self,
        element_id: str,
        asset_id: str,
        icon_element_data: Dict[str, Any],
        parent_id: str = "page:page",
    ) -> Tuple[str, Dict[str, Any]]:
        icon_size = icon_element_data.get("size", "m")
        icon_dimension = self.SIZE_DICT.get(icon_size, 48)
        x = icon_element_data.get("x", self.DEFAULT_X)
        y = icon_element_data.get("y", self.DEFAULT_Y)
        props = icon_element_data.get("props", {})
        w = props.get("w", icon_dimension)
        h = props.get("h", icon_dimension)
        image_shape_id = self._generate_shape_id(element_id)
        icon_url = icon_element_data["src"]
        icon_name = icon_url.split("/")[-1].replace(".svg", "")
        shape_entry = {
            "x": x,
            "y": y,
            "rotation": 0,
            "isLocked": False,
            "opacity": 1,
            "meta": {},
            "id": image_shape_id,
            "type": "image",
            "props": {
                "w": w,
                "h": h,
                "assetId": asset_id,
                "playing": True,
                "url": "",
                "crop": None,
                "flipX": False,
                "flipY": False,
                "altText": icon_name,
            },
            "parentId": parent_id,
            "index": self._generate_index(),
            "typeName": "shape",
        }
        return image_shape_id, shape_entry

    def convert(self) -> Dict[str, Any]:
        if self.styling_data is None:
            self.load_styling_data()

        self.store = {}

        self.store["document:document"] = {
            "gridSize": 10,
            "name": "",
            "meta": {},
            "id": "document:document",
            "typeName": "document",
        }

        self.store["page:page"] = {
            "meta": {},
            "id": "page:page",
            "name": "Page 1",
            "index": "a1",
            "typeName": "page",
        }

        self.index_counter = 2
        asset_map: Dict[str, str] = {}
        icon_elements: Dict[str, Dict[str, Any]] = {}
        regular_elements: Dict[str, Dict[str, Any]] = {}

        for element_id, element_data in self.styling_data.items():
            if element_id.endswith("_icon"):
                icon_elements[element_id] = element_data
            else:
                regular_elements[element_id] = element_data

        for element_id, element_data in regular_elements.items():
            if "type" not in element_data:
                continue

            geo_shape_id, geo_shape = self._create_geo_shape(
                element_id,
                element_data,
            )
            self.store[geo_shape_id] = geo_shape

            icon_element_id = f"{element_id}_icon"
            if icon_element_id in icon_elements:
                icon_element_data = icon_elements[icon_element_id]
                icon_url = icon_element_data.get("src", "")

                if icon_url and icon_url not in asset_map:
                    asset_id, asset_entry = self._create_asset_entry(icon_element_data)
                    self.store[asset_id] = asset_entry
                    asset_map[icon_url] = asset_id
                elif icon_url:
                    asset_id = asset_map[icon_url]
                else:
                    continue

                image_shape_id, image_shape = self._create_image_shape(
                    icon_element_id,
                    asset_id,
                    icon_element_data,
                )
                self.store[image_shape_id] = image_shape

        snapshot = {
            "document": {
                "store": self.store,
                "schema": {
                    "schemaVersion": 2,
                    "sequences": {
                        "com.tldraw.store": 4,
                        "com.tldraw.asset": 1,
                        "com.tldraw.camera": 1,
                        "com.tldraw.document": 2,
                        "com.tldraw.instance": 25,
                        "com.tldraw.instance_page_state": 5,
                        "com.tldraw.page": 1,
                        "com.tldraw.instance_presence": 6,
                        "com.tldraw.pointer": 1,
                        "com.tldraw.shape": 4,
                        "com.tldraw.asset.bookmark": 2,
                        "com.tldraw.asset.image": 5,
                        "com.tldraw.asset.video": 5,
                        "com.tldraw.shape.group": 0,
                        "com.tldraw.shape.text": 2,
                        "com.tldraw.shape.bookmark": 2,
                        "com.tldraw.shape.draw": 2,
                        "com.tldraw.shape.geo": 9,
                        "com.tldraw.shape.note": 8,
                        "com.tldraw.shape.line": 5,
                        "com.tldraw.shape.frame": 0,
                        "com.tldraw.shape.arrow": 5,
                        "com.tldraw.shape.highlight": 1,
                        "com.tldraw.shape.embed": 4,
                        "com.tldraw.shape.image": 4,
                        "com.tldraw.shape.video": 2,
                        "com.tldraw.binding.arrow": 0,
                    },
                },
            },
            "session": {
                "version": 0,
                "currentPageId": "page:page",
                "exportBackground": True,
                "isFocusMode": False,
                "isDebugMode": False,
                "isToolLocked": False,
                "isGridMode": False,
                "pageStates": [
                    {
                        "pageId": "page:page",
                        "camera": {
                            "x": 0,
                            "y": 0,
                            "z": 1,
                        },
                        "selectedShapeIds": [],
                        "focusedGroupId": None,
                    }
                ],
            },
        }

        return snapshot

    def save_snapshot(self, output_path: str = "results/snapshot_converted.json"):
        snapshot = self.convert()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
        assets = [k for k in self.store.keys() if k.startswith("asset:")]
        geo_shapes = [k for k in self.store.keys() if k.startswith("shape:") and self.store[k].get("type") == "geo"]
        image_shapes = [k for k in self.store.keys() if k.startswith("shape:") and self.store[k].get("type") == "image"]
        print(f"Snapshot saved to: {output_path}")
        print(f"  - Total elements: {len(self.styling_data)}")
        print(f"  - Store entries: {len(self.store)}")
        print(f"  - Assets: {len(assets)}")
        print(f"  - Geo shapes: {len(geo_shapes)}")
        print(f"  - Image shapes: {len(image_shapes)}")
        return snapshot


def main():
    print("StylingToTldrawConverter converts positioning-aware styling JSON to TLDraw snapshot.")
    input_path = "results/output_styling_layouted.json"
    output_path = "results/snapshot_converted.json"
    if not Path(input_path).exists():
        print(f"Input file not found: {input_path}")
        return
    converter = StylingToTldrawConverter(styling_json_path=input_path)
    converter.save_snapshot(output_path=output_path)


if __name__ == "__main__":
    main()
