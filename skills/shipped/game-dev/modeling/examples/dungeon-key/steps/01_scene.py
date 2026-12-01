import bpy

scene = bpy.data.scenes.get("DungeonKey") or bpy.data.scenes.new("DungeonKey")
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
bpy.context.window.scene = scene
col = bpy.data.collections.get("DungeonKey") or bpy.data.collections.new("DungeonKey")
if col.name not in scene.collection.children:
    scene.collection.children.link(col)
result = {"scene": scene.name, "collection": col.name, "objects": len(scene.objects)}
