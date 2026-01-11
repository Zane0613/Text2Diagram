# -*- coding: utf-8 -*-
"""
Code Tool - Convert styling.json to Tldraw snapshot format

Pure Python logic implementation (no LLM calls)
"""

import json
import hashlib
from typing import Dict, Any, List, Tuple
from pathlib import Path


class StylingToTldrawConverter:
    """Convert styling.json to Tldraw snapshot format"""

    # Icon size mapping
    SIZE_DICT = {
        "s": 36,
        "m": 48,
        "l": 58,
        "xl": 65.2
    }

    # Default layout parameters
    DEFAULT_X = 500
    DEFAULT_Y = 200
    DEFAULT_SPACING_X = 400
    DEFAULT_SPACING_Y = 150

    def __init__(self, styling_json_path: str = "results/output_styling.json"):
        """
        Initialize converter

        Args:
            styling_json_path: Path to output_styling.json file
        """
        self.styling_json_path = styling_json_path
        print(f"StylingToTldrawConverter initialized with styling_json_path: {styling_json_path}")
        self.styling_data = None
        self.store = {}
        self.asset_counter = 0
        self.shape_counter = 0
        self.index_counter = 1

    def load_styling_data(self) -> Dict[str, Any]:
        """Load styling.json data"""
        with open(self.styling_json_path, 'r', encoding='utf-8') as f:
            self.styling_data = json.load(f)
        return self.styling_data

    def _generate_asset_id(self, icon_url: str) -> str:
        """
        Generate unique asset ID

        Args:
            icon_url: Icon URL

        Returns:
            asset ID in format "asset:xxxx"
        """
        # Use URL hash to generate unique ID
        hash_obj = hashlib.md5(icon_url.encode())
        hash_hex = hash_obj.hexdigest()[:20]
        return f"asset:{hash_hex}"

    def _generate_shape_id(self, element_id: str) -> str:
        """
        Generate unique shape ID

        Args:
            element_id: Element ID (e.g. "N13", "frame_G_Apps")

        Returns:
            shape ID in format "shape:xxxx"
        """
        # Use element ID to generate shape ID
        return f"shape:{element_id}"

    def _generate_index(self) -> str:
        """Generate incrementing index"""
        index = f"a{self.index_counter}"
        self.index_counter += 1
        return index

    def _create_asset_entry(self, icon_data: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        """
        Create asset entry

        Args:
            icon_data: Icon data containing src, size, color

        Returns:
            (asset_id, asset_entry)
        """
        icon_url = icon_data["src"]
        icon_size = icon_data.get("size", "m")

        # Get icon dimensions
        icon_dimension = self.SIZE_DICT.get(icon_size, 48)

        # Generate asset ID
        asset_id = self._generate_asset_id(icon_url)

        # Extract filename from URL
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
                "isAnimated": False
            },
            "meta": {}
        }

        return asset_id, asset_entry

    def _create_geo_shape(
        self,
        element_id: str,
        element_data: Dict[str, Any],
        parent_id: str = "page:page"
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Create geo shape (text box)

        Args:
            element_id: Element ID
            element_data: Complete element data with props, x, y, etc.
            parent_id: Parent element ID

        Returns:
            (shape_id, shape_entry)
        """
        shape_id = f"shape:{element_id}"
        props = element_data.get("props", {})

        # Use coordinates from input data, or default values
        x = element_data.get("x", self.DEFAULT_X)
        y = element_data.get("y", self.DEFAULT_Y)

        # Use width/height from input data if available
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
                "scale": 1
            },
            "parentId": parent_id,
            "index": self._generate_index(),
            "typeName": "shape"
        }

        return shape_id, shape_entry

    def _create_image_shape(
        self,
        element_id: str,
        asset_id: str,
        icon_element_data: Dict[str, Any],
        parent_id: str = "page:page"
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Create image shape (icon)

        Args:
            element_id: Element ID (including _icon suffix)
            asset_id: Associated asset ID
            icon_element_data: Complete icon element data with src, size, color, x, y, props
            parent_id: Parent element ID

        Returns:
            (shape_id, shape_entry)
        """
        icon_size = icon_element_data.get("size", "m")
        icon_dimension = self.SIZE_DICT.get(icon_size, 48)

        # Use coordinates from icon element data
        x = icon_element_data.get("x", self.DEFAULT_X)
        y = icon_element_data.get("y", self.DEFAULT_Y)

        # Use width/height from props if available, otherwise use size-based dimension
        props = icon_element_data.get("props", {})
        w = props.get("w", icon_dimension)
        h = props.get("h", icon_dimension)

        # Generate image shape ID (element_id already includes _icon suffix)
        image_shape_id = self._generate_shape_id(element_id)

        # Extract icon name from URL for altText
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
                "altText": icon_name
            },
            "parentId": parent_id,
            "index": self._generate_index(),
            "typeName": "shape"
        }

        return image_shape_id, shape_entry

    def convert(self) -> Dict[str, Any]:
        """
        Execute conversion from output_styling.json to Tldraw snapshot format

        Returns:
            Tldraw snapshot format dictionary
        """
        # Load data
        if self.styling_data is None:
            self.load_styling_data()

        # Initialize store
        self.store = {}

        # Add document and page metadata
        self.store["document:document"] = {
            "gridSize": 10,
            "name": "",
            "meta": {},
            "id": "document:document",
            "typeName": "document"
        }

        self.store["page:page"] = {
            "meta": {},
            "id": "page:page",
            "name": "Page 1",
            "index": "a1",
            "typeName": "page"
        }

        # Reset index counter (start from a2, since page uses a1)
        self.index_counter = 2

        # Track created assets and icon elements
        asset_map = {}  # icon_url -> asset_id
        icon_elements = {}  # element_id -> icon_element_data (for elements ending with _icon)

        # First pass: separate regular elements from icon elements
        regular_elements = {}
        for element_id, element_data in self.styling_data.items():
            if element_id.endswith("_icon"):
                # This is an icon element
                icon_elements[element_id] = element_data
            else:
                # This is a regular geo element
                regular_elements[element_id] = element_data

        # Second pass: process regular elements and their associated icons
        for element_id, element_data in regular_elements.items():
            # Skip if this is not a valid shape element
            if "type" not in element_data:
                continue

            # Create geo shape using data from input
            geo_shape_id, geo_shape = self._create_geo_shape(
                element_id,
                element_data
            )
            self.store[geo_shape_id] = geo_shape

            # Check if there's a corresponding icon element
            icon_element_id = f"{element_id}_icon"
            if icon_element_id in icon_elements:
                icon_element_data = icon_elements[icon_element_id]
                icon_url = icon_element_data.get("src", "")

                # Create or reuse asset
                if icon_url and icon_url not in asset_map:
                    # Create asset entry
                    asset_id, asset_entry = self._create_asset_entry(icon_element_data)
                    self.store[asset_id] = asset_entry
                    asset_map[icon_url] = asset_id
                elif icon_url:
                    asset_id = asset_map[icon_url]
                else:
                    continue  # Skip if no valid icon URL

                # Create image shape for the icon
                image_shape_id, image_shape = self._create_image_shape(
                    icon_element_id,
                    asset_id,
                    icon_element_data
                )
                self.store[image_shape_id] = image_shape

        # Build complete snapshot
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
                        "com.tldraw.binding.arrow": 0
                    }
                }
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
                            "z": 1
                        },
                        "selectedShapeIds": [],
                        "focusedGroupId": None
                    }
                ]
            }
        }

        return snapshot

    def save_snapshot(self, output_path: str = "results/snapshot_converted.json"):
        """
        Save converted snapshot

        Args:
            output_path: Output file path
        """
        snapshot = self.convert()

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)

        print(f"Snapshot saved to: {output_path}")
        print(f"  - Total elements: {len(self.styling_data)}")
        print(f"  - Store entries: {len(self.store)}")

        # Count different types of elements
        assets = [k for k in self.store.keys() if k.startswith("asset:")]
        geo_shapes = [k for k in self.store.keys() if k.startswith("shape:") and
                     self.store[k].get("type") == "geo"]
        image_shapes = [k for k in self.store.keys() if k.startswith("shape:") and
                       self.store[k].get("type") == "image"]

        print(f"  - Assets: {len(assets)}")
        print(f"  - Geo shapes: {len(geo_shapes)}")
        print(f"  - Image shapes: {len(image_shapes)}")

        return snapshot


def test_converter():
    """
    小型测试函数 - 测试 StylingToTldrawConverter 的基本功能

    功能：
    1. 读取 results/output_styling.json
    2. 转换为 TLDraw snapshot 格式
    3. 保存到 results/snapshot_render.json
    4. 验证转换结果
    """
    import os
    import json

    print("\n" + "=" * 60)
    print("🧪 StylingToTldrawConverter 测试")
    print("=" * 60)

    # 输入输出文件路径
    input_file = "results/output_styling_layouted.json"
    output_file = "results/snapshot_render.json"

    # 1. 检查输入文件
    print(f"\n[1] 检查输入文件: {input_file}")
    if not os.path.exists(input_file):
        print(f"   ❌ 文件不存在")
        return False
    print(f"   ✓ 文件存在")

    # 2. 创建转换器
    print(f"\n[2] 创建转换器实例")
    converter = StylingToTldrawConverter(styling_json_path=input_file)
    print(f"   ✓ 转换器创建成功")

    # 3. 执行转换
    print(f"\n[3] 执行转换")
    try:
        snapshot = converter.convert()
        print(f"   ✓ 转换完成")
    except Exception as e:
        print(f"   ❌ 转换失败: {e}")
        return False

    # 4. 验证结果
    print(f"\n[4] 验证转换结果")

    # 验证结构
    assert 'document' in snapshot, "缺少 document 键"
    assert 'session' in snapshot, "缺少 session 键"
    assert 'store' in snapshot['document'], "缺少 document.store 键"
    print(f"   ✓ 结构验证通过")

    # 统计内容
    store = snapshot['document']['store']
    assets = [k for k in store.keys() if k.startswith('asset:')]
    geo_shapes = [k for k in store.keys() if k.startswith('shape:') and store[k].get('type') == 'geo']
    image_shapes = [k for k in store.keys() if k.startswith('shape:') and store[k].get('type') == 'image']

    print(f"   - Assets: {len(assets)}")
    print(f"   - Geo shapes: {len(geo_shapes)}")
    print(f"   - Image shapes: {len(image_shapes)}")
    print(f"   - Total entries: {len(store)}")

    # 验证 asset-image 链接
    broken_links = 0
    for img_id in image_shapes:
        asset_id = store[img_id].get('props', {}).get('assetId', '')
        if asset_id not in store:
            broken_links += 1

    if broken_links == 0:
        print(f"   ✓ 所有图标正确链接到 assets")
    else:
        print(f"   ❌ 发现 {broken_links} 个断链")
        return False

    # 5. 保存结果
    print(f"\n[5] 保存结果到: {output_file}")
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
        print(f"   ✓ 保存成功")
    except Exception as e:
        print(f"   ❌ 保存失败: {e}")
        return False

    # 测试总结
    print("\n" + "=" * 60)
    print("✅ 测试通过！")
    print(f"   输入: {input_file}")
    print(f"   输出: {output_file}")
    print(f"   格式: TLDraw snapshot (可用于渲染)")
    print("=" * 60)

    return True


def main():
    """Test StylingToTldrawConverter functionality"""
    import os
    from pathlib import Path

    print("=" * 80)
    print("StylingToTldrawConverter Functionality Test")
    print("=" * 80)

    print("\n[Function Description]")
    print("StylingToTldrawConverter converts styling JSON to Tldraw-renderable snapshot format")
    print("- Input: output_styling.json (style definitions)")
    print("- Process: Pure Python logic - creates assets, geo shapes, and image shapes")
    print("- Output: snapshot_render.json (Tldraw snapshot format)")

    # Check input file
    print("\n" + "=" * 80)
    print("[Step 1/5] Check input file")
    print("=" * 80)
    styling_json_path = "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/results/output_styling_layouted.json"

    if not os.path.exists(styling_json_path):
        print(f"ERROR: Input file not found: {styling_json_path}")
        print("Please run StylingDesignerAgent first to generate output_styling.json")
        return

    print(f"OK: Found input file: {styling_json_path}")

    # Create converter
    print("\n" + "=" * 80)
    print("[Step 2/5] Create converter instance")
    print("=" * 80)
    converter = StylingToTldrawConverter(styling_json_path=styling_json_path)
    print("OK: StylingToTldrawConverter created successfully")
    print("  - Converter type: StylingToTldrawConverter")
    print("  - Uses LLM: No (pure Python logic)")
    print(f"  - Icon size mapping: {converter.SIZE_DICT}")

    # Load data
    print("\n" + "=" * 80)
    print("[Step 3/5] Load styling.json")
    print("=" * 80)
    converter.load_styling_data()
    input_element_count = len(converter.styling_data)
    print(f"OK: Successfully loaded {input_element_count} style elements")

    # Count input elements
    input_icon_elements = sum(1 for k in converter.styling_data.keys() if k.endswith('_icon'))
    print(f"  - Total elements: {input_element_count}")
    print(f"  - Icon elements: {input_icon_elements}")

    # Execute conversion
    print("\n" + "=" * 80)
    print("[Step 4/5] Execute format conversion")
    print("=" * 80)
    print("Converting to Tldraw snapshot format...")
    snapshot = converter.convert()
    print("OK: Conversion complete")

    # Count output
    store = snapshot["document"]["store"]
    assets = [k for k in store.keys() if k.startswith("asset:")]
    geo_shapes = [k for k in store.keys() if k.startswith("shape:") and
                 store[k].get("type") == "geo"]
    image_shapes = [k for k in store.keys() if k.startswith("shape:") and
                   store[k].get("type") == "image"]

    print(f"\n  Generated Tldraw components:")
    print(f"    - Assets (icon resources): {len(assets)}")
    print(f"    - Geo shapes (text boxes): {len(geo_shapes)}")
    print(f"    - Image shapes (icons): {len(image_shapes)}")
    print(f"    - Total store entries: {len(store)}")

    # Save result
    print("\n" + "=" * 80)
    print("[Step 5/5] Save output file")
    print("=" * 80)
    output_path = "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/results/snapshot_render.json"
    converter.save_snapshot(output_path)

    # Show examples
    print("\n" + "=" * 80)
    print("[Output Examples]")
    print("=" * 80)

    # Show first asset
    if assets:
        first_asset = assets[0]
        print(f"\nExample Asset (icon resource):")
        print(f"  ID: {first_asset}")
        asset_data = store[first_asset]
        print(f"  Name: {asset_data['props']['name']}")
        print(f"  URL: {asset_data['props']['src']}")
        print(f"  Size: {asset_data['props']['w']}x{asset_data['props']['h']}")

    # Show first geo shape
    if geo_shapes:
        first_geo = geo_shapes[0]
        print(f"\nExample Geo Shape (text box):")
        print(f"  ID: {first_geo}")
        geo_data = store[first_geo]
        print(f"  Position: ({geo_data['x']}, {geo_data['y']})")
        print(f"  Size: {geo_data['props']['w']}x{geo_data['props']['h']}")
        print(f"  Text: {geo_data['props']['text']}")
        print(f"  Color: {geo_data['props']['color']}")

    # Show first image shape
    if image_shapes:
        first_image = image_shapes[0]
        print(f"\nExample Image Shape (icon):")
        print(f"  ID: {first_image}")
        image_data = store[first_image]
        print(f"  Position: ({image_data['x']}, {image_data['y']})")
        print(f"  Size: {image_data['props']['w']}x{image_data['props']['h']}")
        print(f"  Linked Asset: {image_data['props']['assetId']}")

    print("\n" + "=" * 80)
    print("[Test Summary]")
    print("=" * 80)
    print("SUCCESS: StylingToTldrawConverter test completed!")
    print(f"\nFunctionality verified:")
    print(f"  OK: Input: output_styling.json ({input_element_count} style elements)")
    print(f"  OK: Process: Pure Python logic conversion (no LLM)")
    print(f"  OK: Output: snapshot_render.json")
    print(f"    - {len(assets)} icon resources")
    print(f"    - {len(geo_shapes)} text boxes")
    print(f"    - {len(image_shapes)} icons")
    print(f"\nOutput file: {output_path}")
    print(f"Next step: Use Tldraw render service to render as image")
    print("=" * 80)

    # Run small test
    print("\n\n")
    test_converter()


if __name__ == "__main__":
    main()
