# The_word_game (Unreal Engine 5.6)

## Project Overview
- **Engine**: Unreal Engine 5.6 (`C:\Program Files\Epic Games\UE_5.6`)
- **Project File**: `The_word_game.uproject` (Blueprint project with `PythonScriptPlugin` and `EditorScriptingUtilities` enabled)
- **MCP Server**: `unreal-engine` (`Tools/unreal_mcp/server.py`), connecting to the running Unreal Editor 5.6 via Python Remote Execution (`239.0.0.1:6766`, bind `127.0.0.1`).

## Working with Unreal Engine via MCP
1. Always call `ue_get_status` first to confirm Unreal Editor 5.6 is running and reachable.
2. Prefer structured MCP tools (`ue_list_actors`, `ue_spawn_actor`, `ue_modify_actor`, `ue_list_assets`, `ue_create_blueprint`, `ue_save_all`) for routine scene and asset operations.
3. Use `ue_execute_python` (`mode="ExecuteFile"`) for complex Unreal Editor Python API (`import unreal`) workflows such as batch asset creation, DataTables, Material instances, or project automation.
4. Always call `ue_save_all` after making meaningful level or asset changes so work is persisted to disk.
5. Use `ue_take_viewport_screenshot` to visually inspect level changes and `ue_get_recent_logs` to diagnose errors.
