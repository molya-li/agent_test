
# AI Agent CI/CD 流水线架构设计

## 1. 项目背景

项目名称：Agent MCP 自动化测试平台

技术栈：
- Python
- pytest
- MCP
- OpenAI Compatible API
- SQLite
- GitHub Actions
- HTML 测试报告

建设目标：

将已有的 Agent 自动化测试体系接入 CI/CD，
实现代码提交后的自动化验证、质量门禁和测试报告归档。

## 2. Pipeline 设计

Pipeline：Agent MCP CI Pipeline

触发条件：
- Push
- Pull Request
- 手动触发

执行阶段：

### Stage 1：Environment

- 检出代码
- 配置 Python 环境
- 安装依赖
- 检查环境配置

### Stage 2：Smoke Test

- 检查核心模块导入
- 检查配置加载
- 执行基础测试

### Stage 3：Regression Test

- MCP Client 测试
- MCP Agent 测试
- MCP Security 测试
- MCP Contract 测试
- MCP Stability 测试

### Stage 4：Full Test

- 测试数据加载
- Trace Recorder
- Agent Evaluator
- Regression Comparator
- Baseline Store
- Acceptance Checker

### Stage 5：Quality Gate

检查：
- 是否存在失败测试
- 是否存在新增回归缺陷
- 关键测试是否全部通过
- 质量指标是否达到阈值

### Stage 6：Artifact

归档：
- HTML 测试报告
- pytest 测试结果
- Trace JSON
- 执行日志

## 3. Runner 设计

初期使用 GitHub Hosted Runner。

操作系统：Ubuntu

Python 版本：3.12

后续可根据项目部署环境增加 Self-hosted Runner。

## 4. 测试隔离原则

普通 CI：
- 使用 Mock 或本地测试数据
- 不调用真实 LLM API
- 不依赖开发者本地 .env
- 不连接生产数据库

真实 E2E：
- 独立手动触发
- 使用 CI Secrets 管理凭证
- 单独统计 API 成本
- 不与普通离线测试混合

## 5. 发布原则

质量门禁通过后才允许进入发布阶段。

质量门禁失败时：
- 阻断发布
- 保留测试报告
- 输出失败用例
- 记录回归缺陷
