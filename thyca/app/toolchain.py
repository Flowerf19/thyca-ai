"""Shared agent-toolchain builders for ChatApp and Cli (M8 TASK-010/011).

Both entry points assemble the same registry (file tools + task spec +
memory tools) and install MCP specs the same way; the only difference is
how MCP servers are spawned (ChatApp submits onto its loop thread, Cli
awaits directly), so spawning stays at the call sites.
"""
from __future__ import annotations

import time
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

from thyca.agents.act import Act
from thyca.agents.assemble import Assemble
from thyca.agents.loop import AgentLoop
from thyca.agents.observe import Observe
from thyca.agents.think import LLMPort, Think
from thyca.app.summarizing import LlmSummarizer
from thyca.configs import Config
from thyca.conversations.runtime import ConversationManager
from thyca.llms.prompt_manager import PromptManager
from thyca.memories.facade import MemoryFacade
from thyca.tools.builtin import register_file_tools
from thyca.tools.conversation_tools import register_conversation_tools
from thyca.tools.gateway import ToolGateway
from thyca.tools.gateway.background import BackgroundProcs
from thyca.tools.gateway.gateway import tool_kill_spec, tool_read_spec
from thyca.tools.gateway.policy import Policy
from thyca.tools.mcp import MCPManager, StartupDiagnostic
from thyca.tools.memory_tools import register_memory_tools
from thyca.tools.path_guard import PathGuard
from thyca.tools.profile_tools import register_profile_tools
from thyca.tools.registry import ToolRegistry
from thyca.tools.task_store import TaskStore

if TYPE_CHECKING:
    from thyca.vault import VaultService


def build_tool_registry(
    root: Path, cfg: Config, background: BackgroundProcs, *, facade: MemoryFacade | None = None
) -> ToolRegistry:
    """Assemble the file/memory/profile tool registry (no gateway tools, no MCP, no spawn)."""
    registry = ToolRegistry()
    register_file_tools(registry, PathGuard(root), background)
    facade = facade or MemoryFacade(root, timezone_name=cfg.timeline.timezone)
    register_memory_tools(registry, facade)
    register_profile_tools(registry, facade)
    register_conversation_tools(registry)
    return registry


def build_tool_gateway(
    registry: ToolRegistry,
    tasks: TaskStore,
    background: BackgroundProcs,
    *,
    soft_timeout_s: int,
    policy: Policy | None = None,
    vault: VaultService | None = None,
    spec_override=None,
) -> ToolGateway:
    """Assemble the execution front door over the registry + engines,
    and register its poll tools (tool_read, tool_kill).

    INVARIANT: ids are numbered from the current time in milliseconds, so an
    id quoted in saved history never names a result of a later run."""
    gateway = ToolGateway(
        registry,
        tasks,
        background,
        soft_timeout_s=soft_timeout_s,
        policy=policy,
        vault=vault,
        spec_override=spec_override,
        first_id=time.time_ns() // 1_000_000,
    )
    registry.register(tool_read_spec(gateway))
    registry.register(tool_kill_spec(gateway))
    return gateway


def build_agent_loop(
    *,
    conversations: ConversationManager,
    connect: LLMPort,
    act: Act,
    tools: list | None,
    loop_max: int,
    model: str | None,
    pricing: dict | None,
    context_tokens: int | None = None,
    thyca_dir: Path | None = None,
) -> AgentLoop:
    """Assemble one AgentLoop: the shared per-turn wiring for ChatApp and Cli.

    Both entry points wire the same five stages; only the act instance
    (ChatApp reuses one carrying skills_root, Cli builds one per run) and
    the per-turn pieces differ, so those stay parameters."""
    prompts = PromptManager(thyca_dir)
    return AgentLoop(
        conversations=conversations,
        assemble=Assemble(prompts),
        think=Think(connect),
        act=act,
        observe=Observe(conversations),
        loop_max=loop_max,
        tools=tools,
        model=model,
        pricing=pricing,
        prompts=prompts,
        context_tokens=context_tokens,
        summarizer=LlmSummarizer(connect),
    )


def report_spawn_diags(diags: Iterable[StartupDiagnostic], *, err: TextIO) -> None:
    """Print one stderr warning line per failed MCP server spawn."""
    for diag in diags:
        if not diag.ok:
            print(f"warning: mcp {diag.server}: {diag.message}", file=err, flush=True)


def install_mcp_specs(
    registry: ToolRegistry, mcp: MCPManager, *, err: TextIO
) -> None:
    """Upsert MCP tool specs (stub↔live swaps reuse the same names).

    Cross-server name clashes were already reported as spawn diagnostics;
    ``replace`` keeps the latest handler/schema for each accepted name.
    """
    for spec in mcp.tool_specs():
        try:
            registry.replace(spec)
        except ValueError as exc:
            print(str(exc), file=err)
