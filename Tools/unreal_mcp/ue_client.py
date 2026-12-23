"""Unreal Engine 5.6 Python Remote Execution client.

Implements Epic's `ue_py` v1 UDP multicast discovery + TCP command channel
protocol with robust TCP JSON framing and ephemeral local TCP ports so
multiple MCP clients (e.g. Antigravity and Gemini CLI) can coexist cleanly.
"""

from __future__ import annotations

import json
import logging
import os
import socket
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any

PROTOCOL_VERSION = 1
PROTOCOL_MAGIC = "ue_py"

TYPE_PING = "ping"
TYPE_PONG = "pong"
TYPE_OPEN_CONNECTION = "open_connection"
TYPE_CLOSE_CONNECTION = "close_connection"
TYPE_COMMAND = "command"
TYPE_COMMAND_RESULT = "command_result"

MODE_EXEC_FILE = "ExecuteFile"
MODE_EXEC_STATEMENT = "ExecuteStatement"
MODE_EVAL_STATEMENT = "EvaluateStatement"

RECV_BUFFER_SIZE = 16384

logger = logging.getLogger("unreal_mcp.ue_client")
if not logger.handlers:
    _handler = logging.StreamHandler(sys.stderr)
    _handler.setFormatter(logging.Formatter("[unreal-mcp] %(levelname)s: %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)


@dataclass
class RemoteExecutionConfig:
    multicast_group: str = "239.0.0.1"
    multicast_port: int = 6766
    multicast_bind_address: str = "127.0.0.1"
    multicast_ttl: int = 0
    command_bind_address: str = "127.0.0.1"
    command_port: int = 0  # 0 = ephemeral OS-assigned port (avoids multi-client conflicts)
    preferred_project: str = ""
    discover_timeout: float = 2.5
    command_timeout: float = 60.0

    @classmethod
    def from_env(cls) -> "RemoteExecutionConfig":
        group_ep = os.environ.get("UE_MCP_MULTICAST_GROUP", "239.0.0.1:6766")
        if ":" in group_ep:
            host, port_s = group_ep.rsplit(":", 1)
            port = int(port_s)
        else:
            host, port = group_ep, 6766
        return cls(
            multicast_group=host,
            multicast_port=port,
            multicast_bind_address=os.environ.get("UE_MCP_MULTICAST_BIND", "127.0.0.1"),
            multicast_ttl=int(os.environ.get("UE_MCP_MULTICAST_TTL", "0")),
            command_bind_address=os.environ.get("UE_MCP_COMMAND_BIND", "127.0.0.1"),
            command_port=int(os.environ.get("UE_MCP_COMMAND_PORT", "0")),
            preferred_project=os.environ.get("UE_MCP_PROJECT_NAME", ""),
            discover_timeout=float(os.environ.get("UE_MCP_DISCOVER_TIMEOUT", "2.5")),
            command_timeout=float(os.environ.get("UE_MCP_COMMAND_TIMEOUT", "60.0")),
        )


class UnrealConnectionError(RuntimeError):
    """Raised when Unreal Editor cannot be reached via Python Remote Execution."""


def _encode_message(
    msg_type: str,
    source: str,
    dest: str | None = None,
    data: dict[str, Any] | None = None,
) -> bytes:
    payload: dict[str, Any] = {
        "version": PROTOCOL_VERSION,
        "magic": PROTOCOL_MAGIC,
        "type": msg_type,
        "source": source,
    }
    if dest:
        payload["dest"] = dest
    if data:
        payload["data"] = data
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _decode_message(raw: bytes) -> dict[str, Any] | None:
    try:
        obj = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None
    if obj.get("version") != PROTOCOL_VERSION or obj.get("magic") != PROTOCOL_MAGIC:
        return None
    if not obj.get("type") or not obj.get("source"):
        return None
    return obj


class UnrealRemoteClient:
    """Thread-safe Unreal Engine Python Remote Execution client."""

    def __init__(self, config: RemoteExecutionConfig | None = None) -> None:
        self.config = config or RemoteExecutionConfig.from_env()
        self._node_id = str(uuid.uuid4())
        self._lock = threading.RLock()

    def _open_multicast_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        if hasattr(socket, "SO_REUSEPORT"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        else:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.config.multicast_bind_address, self.config.multicast_port))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, self.config.multicast_ttl)
        sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_MULTICAST_IF,
            socket.inet_aton(self.config.multicast_bind_address),
        )
        mreq = socket.inet_aton(self.config.multicast_group) + socket.inet_aton(
            self.config.multicast_bind_address
        )
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        sock.settimeout(0.2)
        return sock

    def _passes_filter(self, msg: dict[str, Any]) -> bool:
        if msg.get("source") == self._node_id:
            return False
        dest = msg.get("dest")
        return not dest or dest == self._node_id

    def discover_nodes(self, timeout: float | None = None) -> list[dict[str, Any]]:
        """Broadcast a UDP ping and collect all responding Unreal Editor nodes."""
        wait = self.config.discover_timeout if timeout is None else timeout
        nodes: dict[str, dict[str, Any]] = {}
        endpoint = (self.config.multicast_group, self.config.multicast_port)
        ping_bytes = _encode_message(TYPE_PING, self._node_id)

        with self._lock:
            sock = self._open_multicast_socket()
            try:
                deadline = time.monotonic() + wait
                last_ping = 0.0
                while time.monotonic() < deadline:
                    now = time.monotonic()
                    if now - last_ping >= 0.5:
                        sock.sendto(ping_bytes, endpoint)
                        last_ping = now
                    try:
                        raw, _addr = sock.recvfrom(65535)
                    except socket.timeout:
                        if nodes and (time.monotonic() - (deadline - wait)) >= 0.4:
                            break
                        continue
                    msg = _decode_message(raw)
                    if msg and self._passes_filter(msg) and msg.get("type") == TYPE_PONG:
                        node_data = dict(msg.get("data") or {})
                        node_data["node_id"] = msg["source"]
                        nodes[msg["source"]] = node_data
            finally:
                sock.close()

        return list(nodes.values())

    def _select_node(self, nodes: list[dict[str, Any]]) -> dict[str, Any]:
        if not nodes:
            raise UnrealConnectionError(
                "找不到執行中的 Unreal Editor 遠端節點。"
                "請確認已開啟 Unreal Editor 5.6 專案，且 Project Settings > Python > Enable Remote Execution 已勾選。"
            )
        preferred = self.config.preferred_project.strip().lower()
        if preferred:
            for node in nodes:
                if str(node.get("project_name", "")).strip().lower() == preferred:
                    return node
        return nodes[0]

    def _recv_json_message(self, conn: socket.socket) -> dict[str, Any]:
        chunks: list[bytes] = []
        decoder = json.JSONDecoder()
        deadline = time.monotonic() + self.config.command_timeout

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("等待 Unreal Editor 回應逾時。")
            conn.settimeout(min(remaining, 5.0))
            try:
                part = conn.recv(RECV_BUFFER_SIZE)
            except socket.timeout:
                continue
            if not part:
                break
            chunks.append(part)
            raw = b"".join(chunks)
            try:
                text = raw.decode("utf-8")
                obj, _idx = decoder.raw_decode(text.lstrip())
                if isinstance(obj, dict):
                    return obj
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue

        if chunks:
            obj = _decode_message(b"".join(chunks))
            if obj:
                return obj
        raise UnrealConnectionError("Unreal Editor 關閉連線，未收到有效的回應。")

    def run_command(
        self,
        command: str,
        exec_mode: str = MODE_EXEC_FILE,
        unattended: bool = True,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Connect to the Unreal Editor node, execute Python code, and return result."""
        with self._lock:
            nodes = self.discover_nodes()
            target = self._select_node(nodes)
            remote_node_id = target["node_id"]

            udp_sock = self._open_multicast_socket()
            tcp_listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP)
            tcp_conn: socket.socket | None = None
            endpoint = (self.config.multicast_group, self.config.multicast_port)

            try:
                tcp_listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                tcp_listen.bind((self.config.command_bind_address, self.config.command_port))
                assigned_ip, assigned_port = tcp_listen.getsockname()
                tcp_listen.listen(1)
                tcp_listen.settimeout(3.0)

                open_msg = _encode_message(
                    TYPE_OPEN_CONNECTION,
                    self._node_id,
                    dest=remote_node_id,
                    data={
                        "command_ip": assigned_ip,
                        "command_port": assigned_port,
                    },
                )

                for _attempt in range(4):
                    udp_sock.sendto(open_msg, endpoint)
                    try:
                        tcp_conn, _peer = tcp_listen.accept()
                        break
                    except socket.timeout:
                        continue

                if tcp_conn is None:
                    raise UnrealConnectionError(
                        f"已發現 Unreal Editor ({target.get('project_name', 'unknown')})，"
                        f"但無法建立 TCP 指令連線 ({assigned_ip}:{assigned_port})。"
                    )

                old_timeout = self.config.command_timeout
                if timeout is not None:
                    self.config.command_timeout = timeout
                try:
                    cmd_msg = _encode_message(
                        TYPE_COMMAND,
                        self._node_id,
                        dest=remote_node_id,
                        data={
                            "command": command,
                            "unattended": unattended,
                            "exec_mode": exec_mode,
                        },
                    )
                    tcp_conn.sendall(cmd_msg)
                    resp = self._recv_json_message(tcp_conn)
                finally:
                    self.config.command_timeout = old_timeout

                if (
                    resp.get("version") != PROTOCOL_VERSION
                    or resp.get("magic") != PROTOCOL_MAGIC
                    or resp.get("type") != TYPE_COMMAND_RESULT
                    or not self._passes_filter(resp)
                ):
                    raise UnrealConnectionError(f"收到非預期的 Unreal 回應格式: {resp}")

                result_data = resp.get("data") or {}
                result_data["_node"] = {
                    "project_name": target.get("project_name"),
                    "engine_version": target.get("engine_version"),
                    "node_id": remote_node_id,
                }
                return result_data
            finally:
                try:
                    close_msg = _encode_message(
                        TYPE_CLOSE_CONNECTION,
                        self._node_id,
                        dest=remote_node_id,
                    )
                    udp_sock.sendto(close_msg, endpoint)
                except Exception:
                    pass
                if tcp_conn is not None:
                    try:
                        tcp_conn.close()
                    except Exception:
                        pass
                try:
                    tcp_listen.close()
                except Exception:
                    pass
                try:
                    udp_sock.close()
                except Exception:
                    pass
