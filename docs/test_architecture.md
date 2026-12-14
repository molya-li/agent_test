#  MCP Agent 自动化测试架构

## 1. 测试目标

建立一套可持续维护的 MCP Agent 自动化测试平台。

覆盖：
- Agent 决策测试
- MCP 工具调用测试
- MCP 协议契约测试
- 测试数据管理
- Trace 调用链追踪
- 自动化质量评估
- 版本回归对比
- HTML 测试报告

## 2. 测试分层

### L1 单元测试

测试最小功能单元。

覆盖：
- 参数校验
- JSON Schema 校验
- 工具白名单
- 指标计算
- 异常处理

原则：
- 不调用真实 LLM
- 不启动真实 MCP Server
- 不依赖真实业务数据库
- 使用 Mock 隔离依赖

### L2 组件测试

测试独立组件的完整行为。

覆盖：
- MCP Agent 决策逻辑
- MCP Tool Adapter
- MCP Client 行为
- Trace 记录器
- 自动化评估器

原则：
- 外部依赖可 Mock
- 验证模块输入、输出和异常行为

### L3 集成测试

测试真实组件之间的协作。

覆盖：
- MCP Client 与 MCP Server 通信
- MCP 工具发现
- MCP 工具调用
- SQLite 数据查询
- 工具执行结果返回

原则：
- 使用真实 MCP 协议
- 使用隔离的测试数据库
- 测试完成后清理资源

### L4 端到端测试

测试真实业务流程。

覆盖：
- 用户输入
- LLM 决策
- 工具选择
- 参数生成
- MCP 工具调用
- 最终回答
- 任务完成情况

原则：
- 真实调用链
- 使用固定测试场景
- 记录模型、Prompt 和测试数据版本
- 对模型输出采用可解释的评估规则

## 3. 测试隔离策略

| 对象 | 隔离方式 |
| --- | --- |
| LLM | Mock 或独立测试配置 |
| SQLite | pytest tmp_path |
| MCP Server | 独立子进程 |
| 测试数据 | 独立 JSON 数据集 |
| 文件输出 | 独立临时目录 |
| Trace | 每次执行独立 Trace ID |

## 4. 测试执行入口

统一入口：
python run_tests.py

测试报告：
reports/mcp_full_test_report.html

## 5. 后续交付

- JSON 测试数据集
- Trace 追踪体系
- Agent 自动化评估器
- 新旧版本回归对比
- HTML 综合测试报告