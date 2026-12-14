
import platform
import sys
from datetime import datetime

import pytest

from evaluation.html_report import HTMLReportGenerator


TEST_FILES = [
    # Day18：MCP 核心测试
    "tests/test_mcp_client.py",
    "tests/test_mcp_agent.py",
    "tests/test_mcp_contract.py",
    "tests/test_mcp_stability.py",
    "tests/test_mcp_security.py",

    # Day19：测试平台能力
    "tests/test_test_case_loader.py",
    "tests/test_trace_recorder.py",
    "tests/test_agent_evaluator.py",
    "tests/test_regression_comparator.py",
]


class TestResultCollector:
    """收集 pytest 的真实执行结果。"""

    def __init__(self):
        self.results = {}

    def pytest_runtest_logreport(self, report):
        # setup / call / teardown 都可能产生失败或跳过
        if report.when not in ("setup", "call"):
            return

        nodeid = report.nodeid

        item = self.results.setdefault(
            nodeid,
            {
                "nodeid": nodeid,
                "module": nodeid.split("::")[0],
                "outcome": "passed",
                "longrepr": "",
            },
        )

        if report.failed:
            item["outcome"] = "failed"
            item["longrepr"] = str(report.longrepr)

        elif report.skipped and item["outcome"] != "failed":
            item["outcome"] = "skipped"

    def get_results(self):
        return list(self.results.values())


def main():
    print("=" * 60)
    print("MCP Agent Day18 + Day19 综合自动化测试")
    print("=" * 60)

    collector = TestResultCollector()

    # 检查测试文件，避免入口配置错误后静默漏测
    from pathlib import Path

    missing_files = [
        file for file in TEST_FILES
        if not Path(file).is_file()
    ]

    if missing_files:
        print("以下测试文件不存在：")
        for file in missing_files:
            print(f"  - {file}")
        return 2

    pytest_args = [
        *TEST_FILES,
        "-v",
        "--tb=long",
    ]

    start_time = datetime.now()

    exit_code = pytest.main(
        pytest_args,
        plugins=[collector],
    )

    end_time = datetime.now()

    test_results = collector.get_results()

    environment = {
        "python_version": sys.version,
        "platform": platform.platform(),
        "project_test_scope": "Day18 + Day19",
        "test_files": len(TEST_FILES),
        "start_time": start_time.isoformat(timespec="seconds"),
        "end_time": end_time.isoformat(timespec="seconds"),
        "duration_seconds": round(
            (end_time - start_time).total_seconds(),
            2,
        ),
        "pytest_exit_code": int(exit_code),
    }

    generator = HTMLReportGenerator(
        output_path="reports/mcp_full_test_report.html"
    )

    report_path = generator.generate(
        test_results=test_results,
        # 当前还没有将 TraceRecorder 注入真实 MCPAgent。
        # 不传入模拟 Trace，避免报告误导。
        trace_records=[],
        # 真实 Agent 评估将在下一阶段统一接入。
        evaluation_result=None,
        regression_result=None,
        environment=environment,
    )

    print("=" * 60)
    print(f"测试执行结束，pytest exit code: {exit_code}")
    print(f"HTML 报告：{report_path.resolve()}")
    print("=" * 60)

    return int(exit_code)


if __name__ == "__main__":
    raise SystemExit(main())
