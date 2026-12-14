
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest

from openai import (
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    AuthenticationError,
)

from client.llm_client import (
    LLMClient,
    LLMTimeoutError,
    LLMConnectionError,
    LLMRateLimitError,
    LLMAuthenticationError,
)


@pytest.fixture
def fake_settings():
    return SimpleNamespace(
        llm_api_key="test-api-key",
        llm_base_url="https://example.com/v1",
        llm_model="test-model",
        test_timeout=30,
        validate_llm_config=lambda: True,
    )


@pytest.fixture
def fake_sdk():
    sdk = MagicMock()

    sdk.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="你好，我是 AI 助手。",
                    tool_calls=None,
                ),
                finish_reason="stop",
            )
        ]
    )

    return sdk


@pytest.fixture
def llm_client(fake_settings, fake_sdk):
    return LLMClient(
        settings=fake_settings,
        sdk_client=fake_sdk,
    )


def test_normal_chat(llm_client, fake_sdk):
    """普通对话请求正常返回。"""

    messages = [
        {
            "role": "user",
            "content": "你好",
        }
    ]

    response = llm_client.chat(messages)

    assert response.choices[0].message.content == "你好，我是 AI 助手。"

    fake_sdk.chat.completions.create.assert_called_once()

    params = fake_sdk.chat.completions.create.call_args.kwargs

    assert params["model"] == "test-model"
    assert params["messages"] == messages
    assert "tools" not in params


def test_function_calling_request(llm_client, fake_sdk):
    """Function Calling 参数正确传递。"""

    messages = [
        {
            "role": "user",
            "content": "查询 A001 订单",
        }
    ]

    tools = [
        {
            "type": "function",
            "function": {
                "name": "query_order",
                "description": "查询订单",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "order_id": {
                            "type": "string"
                        }
                    },
                    "required": ["order_id"],
                },
            },
        }
    ]

    llm_client.chat(
        messages,
        tools=tools,
        tool_choice="auto",
    )

    params = fake_sdk.chat.completions.create.call_args.kwargs

    assert params["tools"] == tools
    assert params["tool_choice"] == "auto"


def test_empty_messages(llm_client):
    """空消息列表应该被拦截。"""

    with pytest.raises(ValueError, match="非空列表"):
        llm_client.chat([])


def test_timeout_error(fake_settings):
    """模拟模型请求超时。"""

    sdk = MagicMock()

    sdk.chat.completions.create.side_effect = APITimeoutError(
        request=httpx.Request("POST", "https://example.com/v1")
    )

    client = LLMClient(fake_settings, sdk)

    with pytest.raises(LLMTimeoutError):
        client.chat([{"role": "user", "content": "你好"}])


def test_connection_error(fake_settings):
    """模拟网络连接失败。"""

    sdk = MagicMock()

    sdk.chat.completions.create.side_effect = APIConnectionError(
        request=httpx.Request("POST", "https://example.com/v1")
    )

    client = LLMClient(fake_settings, sdk)

    with pytest.raises(LLMConnectionError):
        client.chat([{"role": "user", "content": "你好"}])


def test_rate_limit_error(fake_settings):
    """模拟 API 限流。"""

    sdk = MagicMock()

    sdk.chat.completions.create.side_effect = RateLimitError(
        message="Too many requests",
        response=httpx.Response(
            429,
            request=httpx.Request(
                "POST",
                "https://example.com/v1",
            ),
        ),
        body=None,
    )

    client = LLMClient(fake_settings, sdk)

    with pytest.raises(LLMRateLimitError):
        client.chat([{"role": "user", "content": "你好"}])


def test_authentication_error(fake_settings):
    """模拟 API Key 认证失败。"""

    sdk = MagicMock()

    sdk.chat.completions.create.side_effect = AuthenticationError(
        message="Invalid API key",
        response=httpx.Response(
            401,
            request=httpx.Request(
                "POST",
                "https://example.com/v1",
            ),
        ),
        body=None,
    )

    client = LLMClient(fake_settings, sdk)

    with pytest.raises(LLMAuthenticationError):
        client.chat([{"role": "user", "content": "你好"}])
