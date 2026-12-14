
import pytest

from config.version_info import get_version_info


class FakeSettings:
    """隔离测试使用的 Settings，不读取真实 API 凭证。"""

    llm_model = "test-model"


def test_version_info_uses_default_values(monkeypatch):
    """没有额外环境变量时，使用默认版本信息。"""

    monkeypatch.delenv("PROMPT_VERSION", raising=False)
    monkeypatch.delenv("AGENT_VERSION", raising=False)
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.delenv("CI_COMMIT_SHA", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)

    result = get_version_info(
        settings=FakeSettings(),
        dataset_version="dataset-v1"
    )

    assert result["model_version"] == "test-model"
    assert result["prompt_version"] == "prompt-v1"
    assert result["agent_version"] == "local"
    assert result["dataset_version"] == "dataset-v1"
    assert result["environment"] == "local"


def test_version_info_reads_environment_variables(monkeypatch):
    """验证环境变量可以覆盖默认 Prompt、Agent 和环境版本。"""

    monkeypatch.setenv("PROMPT_VERSION", "prompt-v2")
    monkeypatch.setenv("AGENT_VERSION", "agent-v2")
    monkeypatch.setenv("APP_ENV", "staging")

    result = get_version_info(
        settings=FakeSettings(),
        dataset_version="dataset-v2"
    )

    assert result["prompt_version"] == "prompt-v2"
    assert result["agent_version"] == "agent-v2"
    assert result["environment"] == "staging"


def test_github_sha_is_used_as_agent_version(monkeypatch):
    """没有指定 AGENT_VERSION 时，读取 GitHub Commit SHA。"""

    monkeypatch.delenv("AGENT_VERSION", raising=False)
    monkeypatch.setenv("GITHUB_SHA", "abc123")

    result = get_version_info(
        settings=FakeSettings(),
        dataset_version="dataset-v1"
    )

    assert result["agent_version"] == "abc123"


def test_ci_commit_sha_is_used_as_fallback(monkeypatch):
    """没有 GitHub SHA 时，兼容其他 CI 系统的 Commit SHA。"""

    monkeypatch.delenv("AGENT_VERSION", raising=False)
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.setenv("CI_COMMIT_SHA", "def456")

    result = get_version_info(
        settings=FakeSettings(),
        dataset_version="dataset-v1"
    )

    assert result["agent_version"] == "def456"


def test_dataset_version_is_required():
    """禁止生成缺少 Dataset 版本的元数据。"""

    with pytest.raises(ValueError, match="Dataset version"):
        get_version_info(
            settings=FakeSettings(),
            dataset_version=""
        )


def test_model_version_is_required():
    """禁止生成缺少模型版本的元数据。"""

    class EmptySettings:
        llm_model = None

    with pytest.raises(ValueError, match="llm_model"):
        get_version_info(
            settings=EmptySettings(),
            dataset_version="dataset-v1"
        )
