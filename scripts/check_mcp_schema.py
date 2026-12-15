import asyncio
import json

from client.mcp_client import MCPClient


async def main():
    async with MCPClient() as client:
        tools = await client.list_tools()

        print("========== list_tools 原始返回 ==========")
        print("类型：", type(tools))
        print("内容：")
        print(tools)

        print("\n========== query_order 工具详情 ==========")

        for tool in tools:
            print("\n工具对象类型：", type(tool))

            if isinstance(tool, dict):
                print(json.dumps(tool, ensure_ascii=False, indent=2))
                name = tool.get("name")
            else:
                print("工具对象属性：", vars(tool))
                name = getattr(tool, "name", None)

            if name == "query_order":
                print("\nSchema 候选字段：")

                for field in (
                    "inputSchema",
                    "input_schema",
                    "parameters",
                ):
                    if isinstance(tool, dict):
                        value = tool.get(field)
                    else:
                        value = getattr(tool, field, None)

                    print(f"{field} = {value}")


if __name__ == "__main__":
    asyncio.run(main())