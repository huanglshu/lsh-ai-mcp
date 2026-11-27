# Teambition MCP

这是一个独立的 MCP Server 项目，用于直接操作 Teambition 私有化部署实例，
提供登录、项目查询和任务管理能力。它通过 MCP 客户端配置注册和运行，不依赖
Agent 的 Skill 发现机制。批量 Markdown 需求和子任务导入由 `teambition-importer`
负责。

## 环境要求

- Python 3.10+
- `httpx>=0.24.0`
- `mcp[cli]>=1.0.0,<2`（当前代码使用 MCP SDK 1.x 的 `FastMCP` API）

## 快速开始

推荐从已发布的 Nexus group 仓库运行。`pypi-auldey-group` 已开放匿名读取，
无需配置 Nexus 账号或密码：

```json
{
    "command": "uvx",
    "args": [
      "--index",
      "nexus=https://nexus.gdalpha.com/nexus/repository/pypi-auldey-group/simple/",
      "--from",
      "teambition-mcp==2.3.1",
      "teambition-mcp"
    ],
    "env": {
      "TB_EMAIL": "your-email@example.com",
      "TB_PASSWORD": "你的密码"
    }
}
```

将这段配置加入 MCP 客户端的 `mcpServers`，或按客户端版本放进 `mcp.servers`。
重启客户端后，uvx 会从 Nexus 解析并缓存 `teambition-mcp==2.3.1`，然后启动
stdio MCP Server。

- `internal-mcp` 是客户端中的服务器显示名，可以按需要重命名。
- `--index nexus=...` 为 Nexus group 仓库指定名称 `nexus`，地址必须包含
  `/simple/`。该 group 支持匿名读取，因此不需要
  `UV_INDEX_NEXUS_USERNAME` 或 `UV_INDEX_NEXUS_PASSWORD`。
- `--from teambition-mcp==2.3.1` 指定要运行的 Python 包和版本。升级到新版本时
  修改这里，再由客户端重新加载 MCP Server。
- 最后的 `teambition-mcp` 是包内声明的可执行命令。
- `TB_EMAIL` 与 `TB_PASSWORD` 是 Teambition 账号凭据。也可使用 `TB_COOKIE`
  替代账号密码；不要提交真实凭据。

如果改为直接使用要求认证的 hosted 仓库
`pipy-alpha-host`，需要把 `--index` 地址改为该仓库的 `/simple/` 路径，并增加：

```json
{
  "UV_INDEX_NEXUS_USERNAME": "user",
  "UV_INDEX_NEXUS_PASSWORD": "token"
}
```

如需直接使用当前源码目录运行，先安装依赖，再在 MCP 客户端配置中填写账号密码：

```powershell
pip install "httpx>=0.24.0" "mcp[cli]>=1.0.0,<2"
```

VS Code 的 `settings.json`：

```json
{
  "mcp": {
    "servers": {
      "teambition": {
        "command": "python",
        "args": ["<teambition-mcp 项目目录绝对路径>/scripts/teambition_mcp_server.py"],
        "env": {
          "TB_EMAIL": "your-email@example.com",
          "TB_PASSWORD": "你的密码",
          "TB_BASE_URL": "https://i2m.gdalpha.com:4431",
          "TB_ORG_ID": "5be50c1ebe825b60a7ad0894",
          "TB_VERIFY_SSL": "false"
        },
        "type": "stdio"
      }
    }
  }
}
```

保存配置并重启或重新加载 MCP 客户端后，服务会在首次调用工具时自动登录。
客户端会把这些凭据作为进程环境变量传给服务。示例中的值必须由用户在本地填写，
不要把真实账号、密码或 Cookie 写入仓库、日志或对话。

`TB_BASE_URL`、`TB_ORG_ID` 和 `TB_VERIFY_SSL` 的示例值与代码默认值相同，通常
可以省略；需要连接其他私有化部署实例或调整 SSL 校验时，可在客户端 `env` 中
覆盖它们。`TB_VERIFY_SSL` 只有明确设为 `"true"` 时才验证证书。

## 配置方式与优先级

推荐在 MCP 客户端条目中配置 `env`，这样凭据与客户端配置集中管理：

```json
{
  "env": {
    "TB_EMAIL": "your-email@example.com",
    "TB_PASSWORD": "你的密码",
    "TB_BASE_URL": "https://i2m.gdalpha.com:4431",
    "TB_ORG_ID": "5be50c1ebe825b60a7ad0894",
    "TB_VERIFY_SSL": "false"
  }
}
```

也可以使用有效的 `TB_COOKIE`，此时不需要账号密码：

```json
{
  "env": {
    "TB_COOKIE": "你的 Cookie 请求头"
  }
}
```

不通过 MCP 客户端启动、需要直接运行脚本时，可复制 `.env.example` 为 `.env`
并在项目根目录填写。`.env` 不会覆盖客户端或进程已有的同名环境变量，因此
客户端 `env` 的优先级更高。`.env` 已被 Git 忽略，不要提交。

如果已经通过客户端 `env` 提供配置，不需要再创建 `.env`。

## 独立启动

仓库内运行脚本，或使用已安装的 `teambition-mcp` 命令：

```powershell
teambition-mcp
```

安装后的 wheel 默认读取当前工作目录下的 `.env`，也可通过
`TEAMBITION_ENV_FILE` 指定绝对路径。开发环境中仍可直接运行
`python scripts/teambition_mcp_server.py`，它会读取项目根目录的 `.env`。

修改 MCP 客户端中的账号密码后，需要重启或重新加载该 MCP Server，新的进程环境变量
才会生效。

## 配置

| 项           | 值                               |
| ------------ | -------------------------------- |
| 默认服务地址 | `https://i2m.gdalpha.com:4431` |
| 默认组织 ID  | `5be50c1ebe825b60a7ad0894`     |
| 组织名称     | 奥飞娱乐                         |

环境变量：

| 变量名                                  | 说明                                                   | 默认值                           |
| --------------------------------------- | ------------------------------------------------------ | -------------------------------- |
| `TB_BASE_URL`                         | Teambition 服务地址                                    | `https://i2m.gdalpha.com:4431` |
| `TB_ORG_ID`                           | 组织 ID                                                | `5be50c1ebe825b60a7ad0894`     |
| `TB_VERIFY_SSL`                       | 是否验证 SSL 证书                                      | `false`                        |
| `TB_COOKIE`                           | 浏览器 Cookie 请求头；优先于账号密码尝试               | 可选                             |
| `TB_EMAIL`                            | 登录邮箱或手机号                                       | 可选                             |
| `TB_PASSWORD`                         | 登录密码                                               | 可选                             |
| `TB_DEFAULT_PROPOSER_BY_PROJECT_JSON` | 项目默认提出人及字段规则，推荐按 `project_name` 配置 | 可选                             |

至少提供一组可用凭据：`TB_COOKIE`，或同时提供 `TB_EMAIL` 和 `TB_PASSWORD`。
不要把真实凭据写入示例、日志、文档或 Git。

## 工具总览

| 工具              | 功能                                           | 前置条件 |
| ----------------- | ---------------------------------------------- | -------- |
| `login`         | 使用 Cookie 或邮箱密码登录并建立 Session       | 无       |
| `list_projects` | 查询当前用户参与的项目                         | 已登录   |
| `list_tasks`    | 查询指定项目下的任务                           | 已登录   |
| `create_task`   | 在指定项目下创建任务或需求                     | 已登录   |
| `update_task`   | 修改任务标题、备注、执行者、优先级和自定义字段 | 已登录   |
| `delete_task`   | 将任务移到回收站                               | 已登录   |
| `add_involvers` | 为任务添加参与者                               | 已登录   |

## 必要参数

除 `login`、`list_projects` 外，任务相关工具都必须传入明确的 `project_id`。
缺少项目时拒绝执行，避免跨项目误操作。

### create_task

| 参数                   | 类型  | 必填 | 说明                                             |
| ---------------------- | ----- | ---- | ------------------------------------------------ |
| `project_id`         | str   | 是   | 项目 ID                                          |
| `content`            | str   | 是   | 任务标题                                         |
| `executor_id`        | str   | 否   | 执行者用户 ID；空值默认当前登录用户              |
| `note`               | str   | 否   | 任务描述；会自动补齐问题现象、可能原因和需要验证 |
| `priority`           | int   | 否   | `0` 普通、`1` 紧急、`2` 非常紧急           |
| `involver_ids`       | str   | 否   | 参与者用户 ID，多个用逗号分隔                    |
| `dev_days`           | float | 否   | 开发人天，默认 `1`                             |
| `issue_phenomenon`   | str   | 否   | 问题现象                                         |
| `possible_reason`    | str   | 否   | 可能原因                                         |
| `verification_items` | str   | 否   | 需要验证的内容，可多行                           |

未指定提出人时，优先使用项目默认配置；未指定参与者时按项目规则添加默认提出人。
无有效项目的默认提出人时停止并提示补充，不猜测人员。

### update_task

必填 `task_id` 和 `project_id`，并按需传入 `content`、`note`、`executor_id`、
`priority`、`custom_field_id`、`custom_field_type` 或 `custom_field_value`。

### list_tasks

必填 `project_id`；可选 `page_size`、`is_done` 和 `keyword`。

### delete_task

必填 `task_id` 和 `project_id`。删除属于远程写操作，只在用户明确要求时执行。

### add_involvers

必填 `task_id`、`user_ids` 和 `project_id`；多个用户 ID 用逗号分隔。

## 默认行为

- 未指定项目时，不执行任务操作。
- 未指定开发人天时回填为 `1`；非法值回退为 `1` 并在结果中返回 `warnings`。
- 任务备注默认具备问题现象、可能原因和需要验证三部分结构。
- 项目配置和任务流配置按项目缓存，降低重复查询。
- Session 使用持久化 Cookie；网络连接超时自动重试两次。
- `TB_VERIFY_SSL=false` 仅用于受信任的私有化部署自签名证书场景。

## 文档

- [使用指南](docs/Teambition_MCP使用指南.md)
- [Teambition 接口文档](docs/teambition接口文档.md)

## 构建与发布

发布脚本会从 `../pipy-registry` 读取 Nexus 地址和凭据，构建 wheel 与 sdist，
再通过 Twine 上传；凭据不会打印到终端。

```powershell
# 仅构建并验证，不上传
python scripts/publish_nexus.py --dry-run

# 构建并发布到 Nexus
python scripts/publish_nexus.py

# 发布已有 dist/ 产物
python scripts/publish_nexus.py --skip-build
```

发布前请同步提升 `pyproject.toml` 中的 `version`。仓库通常不允许覆盖已有
版本。

## 发布前检查

- [ ] `README.md` 的工具参数说明与服务代码签名一致。
- [ ] 使用指南中的项目必填约束与实际实现一致。
- [ ] `.env.example` 只包含占位值，不包含真实账号、密码或 Cookie。
