import importlib
import os
import sys

import bpy

BLENDER_SKILLS = os.environ.get("BLENDER_SKILLS", os.path.expanduser("~/.claude/skills"))
OUT_DIR = os.environ.get("OUT_DIR") or bpy.path.dirname(bpy.data.filepath)
assert OUT_DIR, "save the .blend first, or set OUT_DIR: an unsaved session has no folder to write to"
sys.path.insert(0, BLENDER_SKILLS + "/blender-export-pipelines/scripts")
import export_asset
importlib.reload(export_asset)
fbx = export_asset.run(preset="roblox", objects=["DungeonKey"], out=OUT_DIR + "/dungeon-key.fbx")
glb = export_asset.run(preset="roblox_gltf", objects=["DungeonKey"], out=OUT_DIR + "/dungeon-key.glb",
                       set=["use_active_scene=True"])
result = {"fbx": fbx["files"], "glb": glb["files"], "warnings": fbx["warnings"] + glb["warnings"]}
