
"""
真实大模型连通性测试入口
"""

from client.llm_client import LLMClient


def main():
    client = LLMClient()

    response = client.chat(
        messages=[
            {
                "role": "system",
                "content": "你是一个专业的电商售后助手。",
            },
            {
                "role": "user",
                "content": "请用三句话介绍什么是接口自动化测试。",
            },
        ],
        temperature=0.7,
    )

    message = response.choices[0].message

    print("=" * 50)
    print("模型名称：", response.model)
    print("结束原因：", response.choices[0].finish_reason)
    print("模型回答：")
    print(message.content)
    print("=" * 50)


if __name__ == "__main__":
    main()
