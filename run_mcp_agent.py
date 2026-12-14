
import asyncio
import logging

from agent.mcp_agent import MCPAgent, MCPAgentMaxStepsExceeded
from config.settings import get_settings


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


async def main():
    settings = get_settings()
    settings.validate_llm_config()

    agent = MCPAgent()

    print("电商售后 MCP Agent 已启动")
    print("输入 exit 退出")

    while True:
        user_input = input("\n用户：").strip()

        if user_input.lower() in {"exit", "quit"}:
            print("Agent 已退出")
            break

        if not user_input:
            continue

        try:
            result = await agent.run(user_input)

            print("\nAgent：")
            print(result["answer"])

            print("\n工具执行记录：")
            for item in result["execution_history"]:
                print(
                    f"第 {item['step']} 轮 | "
                    f"{item['tool_name']} | "
                    f"{item['result']}"
                )

        except MCPAgentMaxStepsExceeded as exc:
            print(f"\n执行终止：{exc}")

        except Exception as exc:
            logging.exception("Agent 执行失败")
            print(f"\n执行失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
