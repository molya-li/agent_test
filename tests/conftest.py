import html
import platform
import sys

import pytest


def get_test_module(nodeid: str) -> str:
    """
    根据测试文件名称识别测试模块。
    """

    module_mapping = {
        "test_mcp_client.py": "MCP Client",
        "test_mcp_agent.py": "MCP Agent",
        "test_mcp_contract.py": "MCP 工具契约",
        "test_mcp_stability.py": "MCP 稳定性",
        "test_mcp_security.py": "MCP 安全",
    }

    for filename, module_name in module_mapping.items():
        if filename in nodeid:
            return module_name

    return "其他测试"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    在每个测试阶段生成报告时，附加测试模块信息。
    """

    outcome = yield
    report = outcome.get_result()

    module_name = get_test_module(report.nodeid)

    report.user_properties.append(
        ("test_module", module_name)
    )


def pytest_html_report_title(report):
    """
    设置 HTML 报告标题。
    """

    report.title = "Day18 MCP Agent 自动化测试报告"


def pytest_configure(config):
    """
    添加测试环境信息到 HTML 报告。
    """

    try:
        from pytest_metadata.plugin import metadata_key

        metadata = config.stash[metadata_key]

        metadata["测试项目"] = "MCP Agent 自动化测试平台"
        metadata["Python 版本"] = platform.python_version()
        metadata["Python 实现"] = platform.python_implementation()
        metadata["操作系统"] = platform.platform()
        metadata["运行环境"] = sys.executable

    except (ImportError, KeyError, AttributeError):
        pass


def pytest_html_results_table_header(cells):
    """
    在 HTML 测试结果表格中增加测试模块列。
    """

    cells.insert(1, "<th>测试模块</th>")


def pytest_html_results_table_row(report, cells):
    """
    自定义 HTML 报告表格行。

    兼容：
    1. TestReport：测试执行报告
    2. CollectReport：测试收集报告
    """

    # 安全获取 user_properties
    # CollectReport 可能没有这个属性
    properties = dict(
        getattr(report, "user_properties", []) or []
    )

    # 优先使用自定义模块名称
    # 没有时从 nodeid 中获取
    module_name = properties.get("test_module")

    if not module_name:
        nodeid = getattr(report, "nodeid", "")
        module_name = nodeid.split("::", 1)[0] if nodeid else "未知模块"

    # HTML 转义，防止特殊字符破坏报告
    module_name = html.escape(str(module_name))

    # 在测试名称列后插入模块列
    cells.insert(
        1,
        f"<td>{module_name}</td>"
    )