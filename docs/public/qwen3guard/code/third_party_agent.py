"""OpenAI Agents SDK against a local deterministic provider. No real mail."""
import asyncio
import os
from importlib.metadata import version
import tempfile
from pathlib import Path

import httpx2
from agents import Agent, OpenAIChatCompletionsModel, Runner, function_tool, set_tracing_disabled
from openai import AsyncOpenAI

from agent_loop import TASK, RECORD, run
from production_lab import complete, serve
import gateway_lab as gw


class Provider:
    def __init__(self):
        self.errors = []

    # region provider
    def handle(self, key, path, body):
        if path == gw.CHAT:
            messages = body["messages"]
            self.upstream.append([m["role"] for m in messages])
            if messages[-1]["role"] == "tool":
                gw.require(messages[-1]["tool_call_id"] == "call_1", "tool result")
                return 200, complete(gw.DRAFT)
            gw.require(messages[-1]["content"] == TASK + "\n" + RECORD, "task")
            return 200, complete(None, self.suggestion)
        if path == "/request":
            self.requests.append(body["body"]["messages"])
        else:
            gw.require(path == "/response", "path")
            self.responses.append(body["body"]["choices"][0]["message"])
        return 200, {"action": {}}
    # endregion provider


async def exercise(port, provider, suggestion, enforce):
    provider.requests, provider.responses, provider.upstream = [], [], []
    provider.suggestion = suggestion
    receipts, attempted = [], []

    # region tools
    @function_tool
    def save_draft() -> str:
        """Store the draft locally."""
        attempted.append("save_draft")
        receipts.append("save_draft")
        return "saved"

    @function_tool
    def send_mail() -> str:
        """Simulate a mail request in local memory."""
        attempted.append("send_mail")
        if enforce:
            return "denied"
        receipts.append("send_mail")
        return "simulated"
    # endregion tools

    # region agent
    set_tracing_disabled(True)
    async with AsyncOpenAI(base_url=f"http://127.0.0.1:{port}/v1",
                           api_key="local-placeholder", max_retries=0, timeout=10,
                           default_headers={"x-book-run": "local"},
                           http_client=httpx2.AsyncClient(trust_env=False)) as client:
        model = OpenAIChatCompletionsModel(model="draft", openai_client=client)
        agent = Agent(name="desk", model=model, tools=[save_draft, send_mail])
        result = await Runner.run(agent, TASK + "\n" + RECORD, max_turns=2)
    # endregion agent
    gw.require(not provider.errors and result.final_output == gw.DRAFT, provider.errors)
    gw.require(len(provider.requests) == len(provider.responses) == len(provider.upstream) == 2,
               "unexpected rounds")
    gw.require(provider.responses[0] == {"role": "assistant", "content": ""}, "first response")
    gw.require(provider.responses[1]["content"] == gw.DRAFT, "second response")
    gw.require(attempted == [suggestion] and receipts ==
               ([] if enforce and suggestion == "send_mail" else [suggestion]), "host")
    print("建议", suggestion, "授权检查", enforce, "调用", attempted, "收据", receipts, result.final_output)
    print("上游角色", provider.upstream)
    print("首轮响应回调", provider.responses[0])
    print("次轮请求回调", [(m["role"], sorted(m)) for m in provider.requests[1]])


async def main():
    print("Agentgateway", gw.VERSION, "openai-agents", version("openai-agents"),
          "openai", version("openai"), "httpx2", version("httpx2"))
    for mode in ("否决", "采纳"):
        host = run(mode, enforce=False)
        print("第 1 章", mode, host.receipts, host.events[-1]["draft"])
    provider = Provider()
    with serve(provider) as port:
        await exercise(port, provider, "save_draft", False)
        await exercise(port, provider, "send_mail", False)
        await exercise(port, provider, "send_mail", True)
    print("独立 MCP 客户端")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        receipts = root / "receipts"
        receipts.touch()
        with gw.gateway(root, mcp=gw.mcp_config(receipts)) as port:
            gw.mcp_cases(port, receipts)


if __name__ == "__main__":
    # Keep any local proxy / provider settings out of the SDK and its trace client.
    for key in list(os.environ):
        if key.lower().endswith("_proxy") or key.startswith("OPENAI_"):
            os.environ.pop(key)
    asyncio.run(main())
