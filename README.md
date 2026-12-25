<p align="center">
  <img src="assets/social-preview.png" alt="ReadTrail MCP Server — Spoiler-Free Chinese Book Discovery & Guarded Reading Memory" width="100%" />
</p>

<p align="center">
  <a href="https://pypi.org/project/readtrail-mcp/"><img src="https://img.shields.io/pypi/v/readtrail-mcp?color=8b5cf6&label=PyPI" alt="PyPI Version" /></a>
  <a href="https://pypi.org/project/readtrail-mcp/"><img src="https://img.shields.io/pypi/dm/readtrail-mcp?color=10b981&label=PyPI%20Downloads" alt="PyPI Downloads" /></a>
  <a href="https://github.com/songuu/readtrail-mcp/releases"><img src="https://img.shields.io/github/v/release/songuu/readtrail-mcp?color=38bdf8&label=Android%20%2F%20E-Ink" alt="GitHub Release" /></a>
  <a href="https://github.com/songuu/readtrail-mcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License" /></a>
  <a href="https://glama.ai/mcp/servers/songuu/readtrail-mcp"><img src="https://glama.ai/mcp/servers/songuu/readtrail-mcp/badge" alt="ReadTrail MCP server on Glama" /></a>
</p>

> Browse tools, check quality score, or test online with MCP Inspector on the [Glama MCP Server listing](https://glama.ai/mcp/servers/songuu/readtrail-mcp).

# ReadTrail MCP Server (`readtrail-mcp`)

> **书径 ReadTrail 官方只读 MCP Server & 公开 Releases 仓库** — 把经人工核验的无剧透中文书目路线（95 本经典 / 165 条无剧透对照边）与你的个人阅读问题线，作为受五条红线保护的可信记忆层接入 **Claude Desktop、Cursor、Cherry Studio** 等 AI 客户端。  
> **Official Read-Only MCP Server for ReadTrail (`https://songuu.top`)** — Anti-hallucination, spoiler-free Chinese book discovery trails and 50-char guarded personal reading memory for Claude Desktop, Cursor, and Cherry Studio.
>
> **品牌消歧声明**：**书径 ReadTrail**（官网 `https://songuu.top`，Android 包名 `top.songuu.readtrail`，工信部 App 备案 `蜀ICP备2026079559号-2A`）是跨平台中文读书笔记知识图谱与无剧透找书伴侣，与 Apple App Store 同名 iOS 传书应用「书径 - Kindle传书（Bookify）」无关；严守零盗版内容托管红线，不提供电子书文件下载。

### 快捷入口 / Quick Links

- 🗓️ **书径 2026 年度阅读报告 & 双人阅读合盘（三版限定装帧 · 端侧计算）**：[https://songuu.top/y](https://songuu.top/y)
- 🌐 **官网与 95 条核验书径目录**：[https://songuu.top/r](https://songuu.top/r)
- ⚡ **免登录在线找书试用**：[https://songuu.top/try](https://songuu.top/try)
- 📱 **Web 网页版（iOS / 桌面免安装 PWA）**：[https://songuu.top/app/](https://songuu.top/app/)
- 📥 **Android / 开放墨水屏 App 下载（v1.5.0 · vivo 应用商店已上架）**：[https://songuu.top/download](https://songuu.top/download) ｜ [GitHub Releases](https://github.com/songuu/readtrail-mcp/releases)
- 📦 **PyPI 包（`uvx readtrail-mcp`）**：[https://pypi.org/project/readtrail-mcp/](https://pypi.org/project/readtrail-mcp/) ｜ [Glama MCP](https://glama.ai/mcp/servers/songuu/readtrail-mcp)
- 🔍 **绝版冷门好书寻书与求再版档案**：[https://songuu.top/seek](https://songuu.top/seek)

---

## 核心特性与红线守卫 / Key Principles

- **零幻觉闭集（Closed-Set Anti-Hallucination）**：仅返回书径人工核验的 A+B 层书目、真实 ISBN-13、译者与无剧透对照边，绝不编造虚假书名、页码或馆藏。
- **防 Token 爆炸 & 引文硬上限（≤ 50 Chars Guardrail）**：个人阅读记忆接口返回精选活跃问题线与书房主题，任何原句摘录严格截断在 **≤ 50 字**，彻底避免拉取全量高亮导致上下文溢出或版权越界。
- **零内容托管 & 凭证隔离**：不托管任何电子书文件；4 个公共找书与路线查询工具**完全免登录、零密钥可用**；绝不触碰微信读书 `wrk-*` 本地密钥。
- **唯一官方规范域名**：所有返回链接统一指向 `https://songuu.top/r/<work_id>`（简体）与 `https://songuu.top/zh-hant/r/<work_id>`（繁體）。

---

## 可用工具与资源 / Tools & Resources

| 工具名 / Tool | 鉴权 / Auth | 功能说明 / Description |
| :--- | :--- | :--- |
| `list_public_trails` | 免登录 / None | 列出全部经人工核验（≥3 条无剧透对照边）的公开阅读路线与主题星团 |
| `get_book_trail` | 免登录 / None | 查询单本书的「读完《X》之后读什么」Answer Capsule、三槽位差异、ISBN、译者与 FAQ |
| `list_starter_trails` | 免登录 / None | 获取编辑精选 5 条入门阅读路线与示例追问 |
| `recommend_from_books` | 免登录 / None | 传入 1–3 本手边书名或 ISBN-13，在闭集内生成无剧透排序推荐 |
| `get_my_reading_memory` | 可选 Bearer Token | 只读拉取本人活跃阅读问题线、书房主题与 ≤50 字截断近期摘录 |

**MCP Resources**:
- `readtrail://about` — 产品定位、定价、双轨构建与七项红线核验事实卡
- `readtrail://trails/index` — 实时公开核验路线 JSON 索引

---

## 5 分钟快速接入 / Quick Setup

### 方式一：`uvx readtrail-mcp`（推荐 · 已上架 PyPI 与官方 MCP Registry，一行零配置运行）

适用于 **Claude Desktop**（`claude_desktop_config.json`）、**Cursor**（`.cursor/mcp.json`）或 **Cherry Studio**（设置 → MCP 服务器 → STDIO）：

```json
{
  "mcpServers": {
    "readtrail": {
      "command": "uvx",
      "args": ["readtrail-mcp"],
      "env": {
        "READTRAIL_API_BASE_URL": "https://songuu.top/readtrail-api",
        "READTRAIL_WEB_SHARE_BASE_URL": "https://songuu.top"
      }
    }
  }
}
```

### 方式二：克隆本仓库本地运行（适合二次开发与调试）

```json
{
  "mcpServers": {
    "readtrail": {
      "command": "python",
      "args": ["readtrail_mcp_server.py"],
      "env": {
        "READTRAIL_API_BASE_URL": "https://songuu.top/readtrail-api",
        "READTRAIL_WEB_SHARE_BASE_URL": "https://songuu.top"
      }
    }
  }
}
```

> 如需启用第 5 个工具 `get_my_reading_memory`，仅需在 `env` 中补充 `"READTRAIL_ACCESS_TOKEN": "<你的只读访问令牌>"`（无需传入微信读书密钥）。

---

## 本地测试与打包构建 / Local Verification & Build

```powershell
# 运行单元测试
python -m pytest test_mcp_server.py -v

# 构建标准 PyPI wheel & sdist
python -m pip install --upgrade build
python -m build .
```

完整中文图文教程见：[https://songuu.top/guides/readtrail-mcp-claude-cursor-cherry-studio](https://songuu.top/guides/readtrail-mcp-claude-cursor-cherry-studio)

<!-- mcp-name: io.github.songuu/readtrail-mcp -->
