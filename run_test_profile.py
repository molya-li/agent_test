
import argparse
import sys

import pytest

from config.test_profiles import get_test_profile


def main():
    parser = argparse.ArgumentParser(
        description="Agent MCP 分层测试执行入口"
    )

    parser.add_argument(
        "--profile",
        choices=["smoke", "regression", "full"],
        default="full",
        help="测试层级",
    )

    args = parser.parse_args()

    test_paths = get_test_profile(args.profile)

    print("\n========== Agent MCP 分层测试 ==========")
    print(f"测试层级：{args.profile}")
    print(f"执行路径：{test_paths}")

    pytest_args = [
        *test_paths,
        "-v",
        "--tb=short",
    ]

    exit_code = pytest.main(pytest_args)

    if exit_code != pytest.ExitCode.OK:
        print(f"\n测试失败，退出码：{exit_code}")
        sys.exit(int(exit_code))

    print("\n测试通过！")


if __name__ == "__main__":
    main()
