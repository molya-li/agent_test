
"""
LLM Client

职责：
1. 连接 OpenAI 兼容的大模型 API
2. 发送普通对话请求
3. 支持 Function Calling
4. 统一处理 API 异常
5. 返回原始模型响应
"""

from openai import (
    OpenAI,
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    APIStatusError,
    AuthenticationError,
)

from config.settings import get_settings


class LLMClientError(Exception):
    """LLM Client 基础异常。"""


class LLMTimeoutError(LLMClientError):
    """模型请求超时。"""


class LLMConnectionError(LLMClientError):
    """模型服务连接失败。"""


class LLMRateLimitError(LLMClientError):
    """模型 API 请求频率超限。"""


class LLMAuthenticationError(LLMClientError):
    """模型 API 身份认证失败。"""


class LLMServerError(LLMClientError):
    """模型服务端异常。"""


class LLMRequestError(LLMClientError):
    """其他模型请求异常。"""


class LLMClient:

    def __init__(self, settings=None, sdk_client=None):
        """
        初始化客户端。

        sdk_client 主要用于单元测试注入 Mock 客户端，
        正常业务调用不需要传入。
        """

        self.settings = settings or get_settings()

        if sdk_client is not None:
            self.client = sdk_client
        else:
            self.settings.validate_llm_config()

            self.client = OpenAI(
                api_key=self.settings.llm_api_key,
                base_url=self.settings.llm_base_url,
                timeout=self.settings.test_timeout,
                max_retries=0,
            )

        self.model = self.settings.llm_model

    def chat(
        self,
        messages,
        tools=None,
        tool_choice="auto",
        **kwargs,
    ):
        """
        发送对话请求。

        参数：
            messages: 对话消息
            tools: Function Calling 工具定义
            tool_choice: 工具调用策略
            kwargs: 其他模型参数

        返回：
            OpenAI ChatCompletion 原始响应
        """

        if not isinstance(messages, list) or not messages:
            raise ValueError("messages 必须是非空列表")

        request_params = {
            "model": self.model,
            "messages": messages,
            **kwargs,
        }

        if tools is not None:
            request_params["tools"] = tools
            request_params["tool_choice"] = tool_choice

        try:
            response = self.client.chat.completions.create(
                **request_params
            )

            if not response.choices:
                raise LLMRequestError("模型返回结果中没有 choices")

            return response

        except APITimeoutError as exc:
            raise LLMTimeoutError(
                f"模型请求超时：{exc}"
            ) from exc

        except RateLimitError as exc:
            raise LLMRateLimitError(
                f"模型 API 请求频率超限：{exc}"
            ) from exc

        except AuthenticationError as exc:
            raise LLMAuthenticationError(
                f"模型 API 认证失败：{exc}"
            ) from exc

        except APIConnectionError as exc:
            raise LLMConnectionError(
                f"模型服务连接失败：{exc}"
            ) from exc

        except APIStatusError as exc:
            raise LLMServerError(
                f"模型 API 返回 HTTP {exc.status_code}：{exc}"
            ) from exc
