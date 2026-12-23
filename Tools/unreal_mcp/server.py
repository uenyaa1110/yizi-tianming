"""Unreal Engine 5.6 MCP Server (via built-in Python Remote Execution).

Exposes structured tools for scene editing, asset inspection, Blueprint creation,
viewport screenshots, console commands, logs, and arbitrary Unreal Python execution.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from ue_client import (
    MODE_EVAL_STATEMENT,
    MODE_EXEC_FILE,
    MODE_EXEC_STATEMENT,
    RemoteExecutionConfig,
    UnrealConnectionError,
    UnrealRemoteClient,
)

PROJECT_DIR = Path(
    os.environ.get("UE_MCP_PROJECT_DIR", Path(__file__).resolve().parents[2])
)
PROJECT_NAME = os.environ.get("UE_MCP_PROJECT_NAME", PROJECT_DIR.name)

_config = RemoteExecutionConfig.from_env()
if not _config.preferred_project:
    _config.preferred_project = PROJECT_NAME

_client = UnrealRemoteClient(_config)
mcp = FastMCP(
    "unreal-engine",
    instructions=(
        "Unreal Engine 5.6 Editor MCP Server using Python Remote Execution. "
        "Use ue_get_status first to verify Unreal Editor is open and reachable. "
        "Use structured tools for common operations, or ue_execute_python for full unreal.* API access."
    ),
)

_JSON_SENTINEL = "__UE_MCP_JSON__:"


def _run_json_script(script_body: str, timeout: float | None = None) -> dict[str, Any]:
    """Execute a Python snippet inside Unreal Editor and parse its JSON payload."""
    wrapped = (
        "import json as _mcp_json, traceback as _mcp_tb, unreal\n"
        "def _mcp_main():\n"
        + "\n".join(f"    {line}" for line in script_body.splitlines())
        + "\n"
        "try:\n"
        "    _mcp_res = _mcp_main()\n"
        f"    print({_JSON_SENTINEL!r} + _mcp_json.dumps({{'ok': True, 'data': _mcp_res}}, ensure_ascii=False, default=str))\n"
        "except Exception as _mcp_exc:\n"
        f"    print({_JSON_SENTINEL!r} + _mcp_json.dumps({{'ok': False, 'error': str(_mcp_exc), 'traceback': _mcp_tb.format_exc()}}, ensure_ascii=False))\n"
    )
    raw = _client.run_command(wrapped, exec_mode=MODE_EXEC_FILE, unattended=True, timeout=timeout)
    output_lines = raw.get("output") or []
    for entry in reversed(output_lines):
        text = entry.get("output", "") if isinstance(entry, dict) else str(entry)
        idx = text.find(_JSON_SENTINEL)
        if idx != -1:
            payload = json.loads(text[idx + len(_JSON_SENTINEL) :].strip())
            if payload.get("ok"):
                return {"success": True, "data": payload.get("data"), "node": raw.get("_node")}
            return {
                "success": False,
                "error": payload.get("error"),
                "traceback": payload.get("traceback"),
                "node": raw.get("_node"),
            }
    return {
        "success": bool(raw.get("success")),
        "result": raw.get("result"),
        "output": output_lines,
        "node": raw.get("_node"),
    }


def _safe_call(fn, *args, **kwargs) -> str:
    try:
        res = fn(*args, **kwargs)
        return json.dumps(res, ensure_ascii=False, indent=2)
    except UnrealConnectionError as exc:
        return json.dumps(
            {
                "success": False,
                "error": str(exc),
                "hint": (
                    f"請開啟 Unreal Engine 5.6 專案: {PROJECT_DIR / (PROJECT_NAME + '.uproject')}，"
                    "確認 PythonScriptPlugin 與 Enable Remote Execution 已啟用。"
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as exc:
        return json.dumps(
            {"success": False, "error": f"{type(exc).__name__}: {exc}"},
            ensure_ascii=False,
            indent=2,
        )


@mcp.tool()
def ue_get_status() -> str:
    """Check whether Unreal Engine 5.6 Editor is running and reachable via Python Remote Execution."""

    def _impl():
        nodes = _client.discover_nodes()
        if not nodes:
            return {
                "connected": False,
                "nodes": [],
                "project_dir": str(PROJECT_DIR),
                "message": "未偵測到執行中的 Unreal Editor 節點。請先啟動 Unreal Editor 開啟專案。",
            }
        info = _run_json_script(
            """
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
return {
    "engine_version": unreal.SystemLibrary.get_engine_version(),
    "project_name": unreal.SystemLibrary.get_game_name(),
    "project_dir": unreal.Paths.project_dir(),
    "current_level": world.get_path_name() if world else None,
}
"""
        )
        return {
            "connected": bool(info.get("success")),
            "nodes": nodes,
            "editor": info.get("data"),
        }

    return _safe_call(_impl)


@mcp.tool()
def ue_execute_python(
    code: str,
    mode: str = "ExecuteFile",
    unattended: bool = True,
) -> str:
    """Execute arbitrary Python code inside the running Unreal Engine 5.6 Editor.

    Args:
        code: Python source code to execute inside Unreal's embedded Python (`unreal` module available).
        mode: One of 'ExecuteFile' (multi-line scripts, recommended), 'ExecuteStatement', or 'EvaluateStatement'.
        unattended: Suppress interactive editor dialogs while running (default True).
    """

    def _impl():
        valid_modes = {MODE_EXEC_FILE, MODE_EXEC_STATEMENT, MODE_EVAL_STATEMENT}
        exec_mode = mode if mode in valid_modes else MODE_EXEC_FILE
        res = _client.run_command(code, exec_mode=exec_mode, unattended=unattended)
        return {
            "success": bool(res.get("success")),
            "result": res.get("result"),
            "output": res.get("output", []),
            "node": res.get("_node"),
        }

    return _safe_call(_impl)


@mcp.tool()
def ue_run_console_command(command: str) -> str:
    """Execute an Unreal Editor console command (e.g. 'stat fps', 'r.ScreenPercentage 100')."""
    script = f"""
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.SystemLibrary.execute_console_command(world, {command!r})
return {{"command": {command!r}, "executed": True}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_get_level_info() -> str:
    """Get information about the currently open level in Unreal Editor."""
    script = """
editor_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = editor_sub.get_editor_world()
actors = actor_sub.get_all_level_actors()
return {
    "level_name": world.get_name() if world else None,
    "level_path": world.get_path_name() if world else None,
    "actor_count": len(actors),
}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_load_level(level_path: str) -> str:
    """Open an existing Unreal level by asset path (e.g. '/Game/Maps/Main')."""
    script = f"""
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
loaded = level_sub.load_level({level_path!r})
return {{"level_path": {level_path!r}, "loaded": bool(loaded)}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_new_level(level_path: str) -> str:
    """Create and open a new blank level at the given asset path (e.g. '/Game/Maps/Level01')."""
    script = f"""
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
created = level_sub.new_level({level_path!r})
return {{"level_path": {level_path!r}, "created": bool(created)}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_save_all() -> str:
    """Save the current level and all dirty assets/packages in Unreal Editor."""
    script = """
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level_saved = level_sub.save_current_level()
assets_saved = unreal.EditorAssetLibrary.save_directory("/Game", only_if_is_dirty=True, recursive=True)
return {"level_saved": bool(level_saved), "assets_saved": bool(assets_saved)}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_list_actors(
    class_filter: str = "",
    name_filter: str = "",
    limit: int = 100,
) -> str:
    """List actors in the current level with optional class/name filters."""
    script = f"""
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = actor_sub.get_all_level_actors()
cf = {class_filter!r}.lower()
nf = {name_filter!r}.lower()
results = []
for a in actors:
    if not a:
        continue
    cls_name = a.get_class().get_name()
    label = a.get_actor_label()
    internal_name = a.get_name()
    if cf and cf not in cls_name.lower():
        continue
    if nf and (nf not in label.lower() and nf not in internal_name.lower()):
        continue
    loc = a.get_actor_location()
    rot = a.get_actor_rotation()
    scl = a.get_actor_scale3d()
    results.append({{
        "label": label,
        "name": internal_name,
        "class": cls_name,
        "folder_path": str(a.get_folder_path()),
        "location": [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
        "rotation": [round(rot.pitch, 3), round(rot.yaw, 3), round(rot.roll, 3)],
        "scale": [round(scl.x, 3), round(scl.y, 3), round(scl.z, 3)],
    }})
    if len(results) >= {max(1, min(limit, 500))}:
        break
return {{"total_in_level": len(actors), "returned": len(results), "actors": results}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_get_actor_details(actor_name: str) -> str:
    """Get detailed information (transform, components, tags) for an actor by label or internal name."""
    script = f"""
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
target = None
for a in actor_sub.get_all_level_actors():
    if a and (a.get_actor_label() == {actor_name!r} or a.get_name() == {actor_name!r}):
        target = a
        break
if target is None:
    raise ValueError(f"找不到 Actor: {{{actor_name!r}}}")
loc = target.get_actor_location()
rot = target.get_actor_rotation()
scl = target.get_actor_scale3d()
comps = []
for c in target.get_components_by_class(unreal.ActorComponent):
    comps.append({{"name": c.get_name(), "class": c.get_class().get_name()}})
return {{
    "label": target.get_actor_label(),
    "name": target.get_name(),
    "class": target.get_class().get_name(),
    "path": target.get_path_name(),
    "folder_path": str(target.get_folder_path()),
    "tags": [str(t) for t in target.tags],
    "location": [loc.x, loc.y, loc.z],
    "rotation": [rot.pitch, rot.yaw, rot.roll],
    "scale": [scl.x, scl.y, scl.z],
    "components": comps,
}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_spawn_actor(
    actor_class_or_asset: str,
    label: str = "",
    location: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
    folder_path: str = "",
) -> str:
    """Spawn an actor in the current level from a UE class name (e.g. 'PointLight', 'StaticMeshActor') or asset path (e.g. '/Game/Blueprints/BP_Tile')."""
    loc = location if location and len(location) == 3 else [0.0, 0.0, 0.0]
    rot = rotation if rotation and len(rotation) == 3 else [0.0, 0.0, 0.0]
    scl = scale if scale and len(scale) == 3 else [1.0, 1.0, 1.0]
    script = f"""
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
spec = {actor_class_or_asset!r}
u_loc = unreal.Vector({loc[0]}, {loc[1]}, {loc[2]})
u_rot = unreal.Rotator({rot[0]}, {rot[1]}, {rot[2]})
actor = None
if spec.startswith("/"):
    asset = unreal.EditorAssetLibrary.load_asset(spec)
    if asset is None:
        raise ValueError(f"找不到資產: {{spec}}")
    actor = actor_sub.spawn_actor_from_object(asset, u_loc, u_rot)
else:
    cls = getattr(unreal, spec, None)
    if cls is None:
        cls = unreal.load_class(None, f"/Script/Engine.{{spec}}")
    if cls is None:
        raise ValueError(f"找不到 Actor 類別: {{spec}}")
    actor = actor_sub.spawn_actor_from_class(cls, u_loc, u_rot)
if actor is None:
    raise RuntimeError(f"無法生成 Actor: {{spec}}")
actor.set_actor_scale3d(unreal.Vector({scl[0]}, {scl[1]}, {scl[2]}))
if {label!r}:
    actor.set_actor_label({label!r})
if {folder_path!r}:
    actor.set_folder_path({folder_path!r})
return {{
    "label": actor.get_actor_label(),
    "name": actor.get_name(),
    "class": actor.get_class().get_name(),
    "location": [actor.get_actor_location().x, actor.get_actor_location().y, actor.get_actor_location().z],
}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_modify_actor(
    actor_name: str,
    location: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
    label: str = "",
    folder_path: str = "",
    properties: dict[str, Any] | None = None,
) -> str:
    """Modify an existing actor's transform, label, folder path, or editor properties."""
    script = f"""
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
target = None
for a in actor_sub.get_all_level_actors():
    if a and (a.get_actor_label() == {actor_name!r} or a.get_name() == {actor_name!r}):
        target = a
        break
if target is None:
    raise ValueError(f"找不到 Actor: {{{actor_name!r}}}")
loc = {location!r}
rot = {rotation!r}
scl = {scale!r}
if loc and len(loc) == 3:
    target.set_actor_location(unreal.Vector(loc[0], loc[1], loc[2]), False, False)
if rot and len(rot) == 3:
    target.set_actor_rotation(unreal.Rotator(rot[0], rot[1], rot[2]), False)
if scl and len(scl) == 3:
    target.set_actor_scale3d(unreal.Vector(scl[0], scl[1], scl[2]))
if {label!r}:
    target.set_actor_label({label!r})
if {folder_path!r}:
    target.set_folder_path({folder_path!r})
props = {properties!r} or {{}}
updated_props = []
for k, v in props.items():
    target.set_editor_property(k, v)
    updated_props.append(k)
return {{
    "label": target.get_actor_label(),
    "name": target.get_name(),
    "updated_properties": updated_props,
}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_delete_actor(actor_name: str) -> str:
    """Delete an actor from the current level by label or internal name."""
    script = f"""
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
target = None
for a in actor_sub.get_all_level_actors():
    if a and (a.get_actor_label() == {actor_name!r} or a.get_name() == {actor_name!r}):
        target = a
        break
if target is None:
    raise ValueError(f"找不到 Actor: {{{actor_name!r}}}")
label = target.get_actor_label()
deleted = actor_sub.destroy_actor(target)
return {{"actor": label, "deleted": bool(deleted)}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_list_assets(
    path: str = "/Game",
    recursive: bool = True,
    class_filter: str = "",
    limit: int = 200,
) -> str:
    """List assets in the Content Browser under the given path (default '/Game')."""
    script = f"""
reg = unreal.AssetRegistryHelpers.get_asset_registry()
assets = reg.get_assets_by_path({path!r}, recursive={bool(recursive)})
cf = {class_filter!r}.lower()
items = []
for ad in assets:
    cls_name = str(ad.asset_class_path.asset_name)
    if cf and cf not in cls_name.lower():
        continue
    items.append({{
        "name": str(ad.asset_name),
        "package_name": str(ad.package_name),
        "class": cls_name,
    }})
    if len(items) >= {max(1, min(limit, 500))}:
        break
return {{"path": {path!r}, "total_found": len(assets), "returned": len(items), "assets": items}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_create_folder(folder_path: str) -> str:
    """Create a folder in the Content Browser (e.g. '/Game/Blueprints')."""
    script = f"""
ok = unreal.EditorAssetLibrary.make_directory({folder_path!r})
return {{"folder_path": {folder_path!r}, "created": bool(ok)}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_create_blueprint(
    name: str,
    package_path: str = "/Game/Blueprints",
    parent_class: str = "Actor",
) -> str:
    """Create a new Blueprint asset (supports Actor, Pawn, Character, PlayerController, GameModeBase, UserWidget, etc.)."""
    script = f"""
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
unreal.EditorAssetLibrary.make_directory({package_path!r})
parent_name = {parent_class!r}
if parent_name == "UserWidget":
    factory = unreal.WidgetBlueprintFactory()
    bp = asset_tools.create_asset({name!r}, {package_path!r}, unreal.WidgetBlueprint, factory)
else:
    factory = unreal.BlueprintFactory()
    p_cls = getattr(unreal, parent_name, None)
    if p_cls is None:
        p_cls = unreal.load_class(None, parent_name)
    if p_cls is None:
        raise ValueError(f"找不到父類別: {{parent_name}}")
    factory.set_editor_property("parent_class", p_cls)
    bp = asset_tools.create_asset({name!r}, {package_path!r}, unreal.Blueprint, factory)
if bp is None:
    raise RuntimeError("建立 Blueprint 失敗，請確認同名資產是否已存在。")
unreal.EditorAssetLibrary.save_loaded_asset(bp)
return {{
    "name": bp.get_name(),
    "path": bp.get_path_name(),
    "parent_class": parent_name,
}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_take_viewport_screenshot(
    filename: str = "mcp_viewport.png",
    res_x: int = 1280,
    res_y: int = 720,
) -> str:
    """Capture a screenshot of the active Unreal Editor viewport and return its saved path."""
    out_dir = PROJECT_DIR / "Saved" / "Screenshots" / "MCP"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    if not safe_name.lower().endswith(".png"):
        safe_name += ".png"
    target_path = str((out_dir / safe_name).resolve())
    script = f"""
unreal.AutomationLibrary.take_high_res_screenshot({int(res_x)}, {int(res_y)}, {target_path!r})
return {{"path": {target_path!r}, "resolution": [{int(res_x)}, {int(res_y)}]}}
"""
    return _safe_call(_run_json_script, script)


@mcp.tool()
def ue_get_recent_logs(lines: int = 60) -> str:
    """Read the most recent lines from the project's Unreal Editor log file (works even if Unreal Editor is closed)."""
    log_dir = PROJECT_DIR / "Saved" / "Logs"
    primary_log = log_dir / f"{PROJECT_NAME}.log"
    if not primary_log.exists():
        candidates = sorted(log_dir.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True) if log_dir.exists() else []
        if not candidates:
            return json.dumps({"success": False, "error": f"在 {log_dir} 找不到任何 .log 檔。"}, ensure_ascii=False)
        primary_log = candidates[0]
    try:
        all_lines = primary_log.read_text(encoding="utf-8", errors="replace").splitlines()
        tail = all_lines[-max(1, min(lines, 500)) :]
        return json.dumps(
            {
                "success": True,
                "log_file": str(primary_log),
                "line_count": len(tail),
                "lines": tail,
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as exc:
        return json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="stdio")
