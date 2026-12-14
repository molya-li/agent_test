
import os


def get_version_info(settings, dataset_version: str) -> dict:
    """
    生成本次 Agent 测试运行的版本元数据。

    参数：
        settings:
            项目现有的 Settings 配置对象。

        dataset_version:
            从实际 Dataset 文件中读取的版本号。
    """

    # 1. 模型版本：读取项目已有 Settings
    model_version = getattr(settings, "llm_model", None)

    if not model_version:
        raise ValueError("llm_model 未配置")

    # 2. Prompt 版本：从环境变量读取
    prompt_version = os.getenv(
        "PROMPT_VERSION",
        "prompt-v1"
    )

    # 3. Agent 版本：优先使用 CI 注入的 Git Commit SHA
    agent_version = (
        os.getenv("AGENT_VERSION")
        or os.getenv("GITHUB_SHA")
        or os.getenv("CI_COMMIT_SHA")
        or "local"
    )

    # 4. 运行环境
    app_env = os.getenv("APP_ENV", "local")

    # 5. Dataset 版本必须来自实际数据集文件
    if not dataset_version:
        raise ValueError("Dataset version 未配置")

    return {
        "model_version": model_version,
        "prompt_version": prompt_version,
        "agent_version": agent_version,
        "dataset_version": dataset_version,
        "environment": app_env,
    }
