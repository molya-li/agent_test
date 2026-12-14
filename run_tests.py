import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parent

REPORT_DIR = PROJECT_ROOT / "reports"

REPORT_FILE = REPORT_DIR / "mcp_full_test_report.html"


def main():
    """
    MCP Agent 全量自动化回归测试入口。
    """

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    test_files = [
        "tests/test_mcp_client.py",
        "tests/test_mcp_agent.py",
        "tests/test_mcp_contract.py",
        "tests/test_mcp_stability.py",
        "tests/test_mcp_security.py",
    ]

    test_paths = [
        str(PROJECT_ROOT / path)
        for path in test_files
    ]

    args = [
        *test_paths,

        "-v",

        "-ra",

        "--tb=short",

        f"--html={REPORT_FILE}",

        "--self-contained-html",
    ]

    print("=" * 60)
    print("Day18 MCP Agent 自动化回归测试")
    print("=" * 60)

    print("\n本次测试模块：")

    for test_file in test_files:
        print(f"  - {test_file}")

    print("\nHTML 报告路径：")
    print(REPORT_FILE)

    print("\n开始执行测试...")
    print("=" * 60)

    exit_code = pytest.main(args)

    print("\n" + "=" * 60)
    print("自动化测试执行结束")
    print("=" * 60)

    if REPORT_FILE.exists():
        print(f"\nHTML 报告已生成：{REPORT_FILE}")
    else:
        print("\n警告：HTML 报告未生成，请检查 pytest-html 是否安装。")

    if exit_code == 0:
        print("\n测试结果：全部通过")
    elif exit_code == 1:
        print("\n测试结果：存在测试失败")
    elif exit_code == 2:
        print("\n测试结果：测试执行被中断")
    elif exit_code == 3:
        print("\n测试结果：pytest 内部错误")
    elif exit_code == 4:
        print("\n测试结果：pytest 命令行参数错误")
    elif exit_code == 5:
        print("\n测试结果：没有收集到测试用例")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
    