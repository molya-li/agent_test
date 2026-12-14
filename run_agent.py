
from agent.agent import Agent


def main():

    agent = Agent()

    print("=" * 60)
    print("电商智能售后 Agent")
    print("输入 exit 退出")
    print("=" * 60)

    while True:

        user_input = input("\n用户：").strip()

        if user_input.lower() == "exit":
            print("Agent 已退出。")
            break

        if not user_input:
            print("请输入问题。")
            continue

        try:
            result = agent.run(user_input)

            print("\nAgent：")
            print(result["answer"])

            print("\n工具执行记录：")

            for item in result["execution_history"]:
                print(
                    f"第 {item['step']} 轮："
                    f"{item['tool_name']}"
                )

            print(
                f"\n总执行轮数：{result['total_steps']}"
            )

        except Exception as exc:
            print(f"\nAgent 执行失败：{exc}")


if __name__ == "__main__":
    main()
