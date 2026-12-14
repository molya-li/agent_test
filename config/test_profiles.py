
"""
统一维护不同测试层级对应的 pytest 参数。

Smoke:
    快速验证核心能力。

Regression:
    核心功能回归。

Full:
    完整离线测试。
"""

TEST_PROFILES = {
    "smoke": [
        "tests/test_mcp_agent.py",
        "tests/test_test_case_loader.py",
    ],
    "regression": [
        "tests/test_mcp_agent.py",
        "tests/test_mcp_client.py",
        "tests/test_mcp_contract.py",
        "tests/test_mcp_security.py",
        "tests/test_mcp_stability.py",
    ],
    "full": [
        "tests",
    ],
}


def get_test_profile(profile: str) -> list[str]:
    """获取测试层级对应的 pytest 路径。"""

    if profile not in TEST_PROFILES:
        raise ValueError(
            f"未知测试层级：{profile}，"
            f"可选值：{list(TEST_PROFILES)}"
        )

    return TEST_PROFILES[profile].copy()
