
import pytest

from config.settings import Settings


def test_default_agent_settings():
    """验证 Agent 默认配置。"""

    settings = Settings(_env_file=None)

    assert settings.agent_max_steps == 10
    assert settings.agent_max_retries == 2
    assert settings.test_timeout == 30


# def test_valid_llm_config():
#     """验证完整的大模型配置。"""

#     settings = Settings(
#         _env_file=None,
#         llm_base_url="https://example.com/v1",
#         llm_api_key="test-api-key",
#         llm_model="test-model",
#     )

#     assert settings.validate_llm_config() is True


def test_missing_llm_config():
    """缺少配置时应该明确报错。"""

    settings = Settings(_env_file=None)

    with pytest.raises(ValueError, match="LLM_BASE_URL"):
        settings.validate_llm_config()


def test_invalid_agent_max_steps():
    """Agent 最大执行步数不能小于等于零。"""

    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            agent_max_steps=0,
        )
