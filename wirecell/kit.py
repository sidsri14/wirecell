"""Register WireCell as an Agent Learning Kit (ALK) world.

ALK's SimulationRunner drives a registered environment; the grade lives in
each test case's `metadata["cell_grade"]`.  Targets can be agent files
(process-isolated) or any agent object ALK accepts.
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any

import fi.alk.simulate as S
from fi.simulate.agent.generic import wrap_agent
from fi.simulate.agent.wrapper import AgentInput, AgentResponse
from fi.simulate.environments.base import EnvironmentManifest
from fi.simulate.runtime.capabilities import EndpointCapabilities
from fi.simulate.simulation.models import TestCaseResult, TestReport

from .run import AgentProcess, play
from .world import LEVELS, World

WORLD = "wirecell"


class AgentFile:
    """An agent in a Python file: `path/to/agent.py` or `path/to/agent.py:ClassName`."""

    def __init__(self, spec: str, salt: str = "") -> None:
        self.spec = spec
        self.salt = salt

    async def call(self, turn):  # only the wirecell world runs agent files
        raise RuntimeError("AgentFile runs inside the wirecell world")


@S.register_environment(WORLD)
class WireCellWorld:
    manifest = EnvironmentManifest(
        name=WORLD,
        world_kinds=["conversation"],
        capabilities=EndpointCapabilities(text=True),
    )

    async def run(self, spec, *, target=None, **_: Any) -> TestReport:
        shifts = spec.environment.config["shifts"]
        salt = getattr(target, "salt", "")
        results = []
        for persona, shift in zip(spec.scenario.dataset, shifts):
            if shift["level"] not in LEVELS:
                raise ValueError(f"unknown level {shift['level']!r}")
            world = World(shift["level"], shift["seed"], salt)
            results.append(await self._shift(world, persona, target))
        return TestReport(results=results)

    async def _shift(self, world: World, persona, target) -> TestCaseResult:
        loop = asyncio.get_running_loop()
        if isinstance(target, AgentFile):
            agent = AgentProcess(target.spec)
            try:
                cell = await asyncio.to_thread(play, world, agent.act)
            finally:
                agent.close()
        else:
            wrapper, thread = wrap_agent(target), uuid.uuid4().hex

            def act(messages, tools):
                turn = AgentInput(thread_id=thread, messages=messages, new_message=messages[-1], tools=tools)
                reply = asyncio.run_coroutine_threadsafe(wrapper.call(turn), loop).result()
                if isinstance(reply, AgentResponse):
                    return {"content": reply.content, "tool_calls": reply.tool_calls or []}
                return {"content": str(reply)}

            cell = await asyncio.to_thread(play, world, act)

        messages = cell.pop("messages")
        cell.pop("trace", None)
        return TestCaseResult(
            persona=persona,
            transcript="\n".join(f"{m['role']}: {m['content']}" for m in messages if m.get("content")),
            messages=messages,
            tool_calls=[c for m in messages for c in m.get("tool_calls", []) if isinstance(c, dict)],
            metadata={"cell_grade": cell},
        )


def simulate(target: Any, shifts: list[dict]) -> S.SimulationReport:
    """Run shifts through the Agent Learning Kit and return its report."""
    for shift in shifts:
        if shift["level"] not in LEVELS:
            raise ValueError(f"level must be one of {sorted(LEVELS)}")
    spec = S.SimulationSpec(
        run_id=f"wirecell-{uuid.uuid4().hex[:8]}",
        environment=S.EnvironmentSpec(
            adapter=WORLD,
            world_kind=S.WorldKinds.CONVERSATION,
            config={"shifts": shifts},
        ),
        target=S.AgentEndpointSpec(adapter=S.TargetAdapters.CALLABLE),
        simulator=S.SimulatorPolicySpec(adapter=S.SimulatorAdapters.SYNTHETIC_USER),
        scenario=S.Scenario(
            name="wirecell",
            dataset=[
                S.Persona(
                    persona={"name": "Insertion cell"},
                    situation=f"A {s['level']} shift at the wire-harness terminal cell.",
                    outcome="Every required terminal is seated with no damage and no defective part inserted.",
                )
                for s in shifts
            ],
        ),
    )
    return asyncio.run(S.SimulationRunner().run(spec, target=target))
