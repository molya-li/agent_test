
"""
项目统一配置中心

负责：
1. 加载 .env 环境变量
2. 管理大模型 API 配置
3. 管理 Agent 执行参数
4. 管理测试参数
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # 大模型配置
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None

    # Agent 配置
    agent_max_steps: int = Field(default=10, gt=0)
    agent_max_retries: int = Field(default=2, ge=0)

    # 测试配置
    test_timeout: int = Field(default=30, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    def validate_llm_config(self):
        """
        检查大模型配置是否完整。

        不在项目启动时直接强制校验，
        允许不依赖真实 API 的单元测试运行。
        """

        missing = []

        if not self.llm_base_url:
            missing.append("LLM_BASE_URL")

        if not self.llm_api_key:
            missing.append("LLM_API_KEY")

        if not self.llm_model:
            missing.append("LLM_MODEL")

        if missing:
            raise ValueError(
                f"大模型配置缺失：{', '.join(missing)}"
            )

        return True


@lru_cache
def get_settings():
    """
    获取全局配置实例。

    使用缓存，避免每次调用都重新读取环境变量。
    """

    return Settings()
