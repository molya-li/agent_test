
import asyncio

import pytest

from client.mcp_client import MCPClient, MCPClientError


FAULT_SERVER = "mcp_server.fault_injection_server"

@pytest.mark.smoke
@pytest.mark.asyncio
async def test_mcp_request_timeout():
    """Server 响应超过客户端等待上限时，应返回超时异常。"""
    async with MCPClient(server_module=FAULT_SERVER) as client:
        with pytest.raises(MCPClientError, match="调用超时"):
            await client.call_tool(
                "delay_response",
                {"seconds": 3},
                timeout=0.5,
            )

@pytest.mark.smoke
@pytest.mark.asyncio
async def test_mcp_server_abnormal_exit():
    """Server 进程退出后，Client 应识别通信失败。"""
    async with MCPClient(server_module=FAULT_SERVER) as client:
        with pytest.raises(MCPClientError):
            await client.call_tool(
                "crash_server",
                {},
                timeout=5,
            )


@pytest.mark.smoke
@pytest.mark.asyncio
async def test_mcp_client_reconnect_after_close():
    """关闭旧连接后，使用同一个 Client 对象重新建立连接。"""
    client = MCPClient(server_module=FAULT_SERVER)

    await client.connect()

    first_tools = await client.list_tools()

    assert "echo" in {
        tool["name"] for tool in first_tools
    }

    await client.close()

    assert client.session is None
    assert client._connected is False

    await client.connect()

    second_tools = await client.list_tools()

    assert "echo" in {
        tool["name"] for tool in second_tools
    }

    await client.close()

@pytest.mark.smoke
@pytest.mark.asyncio
async def test_mcp_concurrent_calls():
    """并发请求时，每个调用都应收到自己的响应。"""
    async with MCPClient(server_module=FAULT_SERVER) as client:
        tasks = [
            client.call_tool(
                "echo",
                {"value": f"request-{index}"},
            )
            for index in range(20)
        ]

        results = await asyncio.gather(*tasks)

    assert len(results) == 20

    returned_values = []

    for result in results:
        assert result["is_error"] is False

        structured = result["structured_content"]

        assert structured is not None
        assert structured["success"] is True

        returned_values.append(structured["value"])

    assert set(returned_values) == {
        f"request-{index}" for index in range(20)
    }

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_close_is_idempotent():
    """重复关闭连接不应产生异常。"""
    client = MCPClient(server_module=FAULT_SERVER)

    await client.connect()

    await client.close()
    await client.close()

    assert client.session is None
    assert client._connected is False

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_rejects_invalid_timeout():
    """超时时间必须大于零。"""
    async with MCPClient(server_module=FAULT_SERVER) as client:
        with pytest.raises(ValueError, match="timeout"):
            await client.call_tool(
                "echo",
                {"value": "test"},
                timeout=0,
            )

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_connection_failure():
    """Server 模块不存在时，Client 应明确报告连接失败。"""
    client = MCPClient(
        server_module="mcp_server.module_does_not_exist"
    )

    with pytest.raises(MCPClientError, match="连接失败"):
        await client.connect()

    assert client.session is None
    assert client._connected is False

    await client.close()
