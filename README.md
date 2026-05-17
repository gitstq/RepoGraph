<p align="center">
  <a href="https://github.com/gitstq/RepoGraph">
    <img src="https://img.shields.io/badge/RepoGraph-v0.1.0-blue.svg" alt="Version">
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/Python-3.9%2B-green.svg" alt="Python 3.9+">
  </a>
  <a href="https://github.com/gitstq/RepoGraph/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="MIT License">
  </a>
  <a href="https://github.com/gitstq/RepoGraph/actions">
    <img src="https://img.shields.io/badge/Tests-89%20passed-success.svg" alt="Tests">
  </a>
  <a href="https://github.com/gitstq/RepoGraph">
    <img src="https://img.shields.io/badge/Dependencies-0%20required-brightgreen.svg" alt="Zero Dependencies">
  </a>
</p>

<h1 align="center">RepoGraph</h1>

<p align="center">
  <strong>Lightweight Code Repository Knowledge Graph Generator & Intelligent Query CLI Tool</strong><br>
  轻量级代码仓库知识图谱生成与智能查询 CLI 工具
</p>

<p align="center">
  <a href="#lang-zh-cn">简体中文</a> &nbsp;|&nbsp;
  <a href="#lang-zh-tw">繁體中文</a> &nbsp;|&nbsp;
  <a href="#lang-en">English</a>
</p>

---

<!-- lang-zh-cn -->

## 简体中文

### 🎉 项目介绍

**RepoGraph** 是一款轻量级的代码仓库知识图谱生成与智能查询 CLI 工具。它能够自动解析代码仓库中的源文件，提取函数、类、导入关系、调用链等结构化信息，构建出完整的代码知识图谱，并提供强大的命令行查询能力。

#### 解决的用户痛点

在日常开发工作中，我们经常面临以下困境：

- **接手陌生项目时无从下手**：面对大量源码，难以快速理解整体架构和模块关系
- **代码依赖关系不清晰**：修改一处代码，不确定会影响哪些下游模块
- **函数调用链路追踪困难**：排查 Bug 时需要层层追溯调用关系，效率低下
- **现有工具过于笨重**：LSP 服务器配置复杂，IDE 全局搜索功能有限，重型分析工具安装依赖多

#### 自研差异化亮点

- **零外部必须依赖**：仅依赖 Python 标准库（`sqlite3`、`argparse`、`os` 等），`pip install` 即可使用，无需安装 Node.js、Java 运行时等额外环境
- **多语言支持**：一套工具同时支持 Python、JavaScript、TypeScript、Go、Rust、Java 六种主流编程语言
- **增量索引**：基于文件 SHA256 哈希的增量更新机制，只重新解析变更过的文件，大幅提升重复索引效率
- **内置交互式 REPL**：提供类似数据库客户端的交互式查询体验，支持命令历史和自动补全
- **Graphviz DOT 导出**：一键将代码图谱导出为 DOT 格式，配合 Graphviz 可视化生成精美的依赖关系图

#### 灵感来源

RepoGraph 的灵感来源于对代码可理解性的追求——我们相信，好的工具应该让开发者像浏览地图一样浏览代码仓库。通过将代码结构转化为图谱，开发者可以直观地看到模块间的关联、追踪调用链路、理解架构全貌，从而显著提升代码阅读和项目维护的效率。

---

### ✨ 核心特性

| 特性 | 说明 |
|------|------|
| 🌐 **多语言解析** | 支持 **Python / JavaScript / TypeScript / Go / Rust / Java** 六种主流语言 |
| 📊 **知识图谱构建** | 自动提取函数、类、方法、变量、导入等代码实体及其关系 |
| 🔍 **智能查询引擎** | 支持按名称/正则搜索函数、类，查看调用图和依赖关系 |
| 💾 **SQLite 持久化** | 使用 SQLite3 存储图谱数据，轻量高效，无需额外数据库服务 |
| ⚡ **增量索引** | 基于 SHA256 文件哈希，仅重新解析变更文件，**秒级增量更新** |
| 🖥️ **交互式 REPL** | 内置命令行交互环境，支持 Tab 补全和命令历史 |
| 📤 **多格式导出** | 支持 **JSON** 和 **Graphviz DOT** 格式导出 |
| 🎨 **Rich 美化输出** | 可选安装 `rich` 库，获得彩色终端输出体验 |
| 📦 **零外部依赖** | 核心功能仅依赖 Python 标准库，**pip install 即用** |
| ✅ **89 个单元测试** | 全部通过，覆盖解析、图谱构建、查询引擎等核心模块 |
| 🗂️ **智能目录过滤** | 自动跳过 `node_modules`、`venv`、`__pycache__`、`.git` 等非源码目录 |

---

### 🚀 快速开始

#### 环境要求

- **Python 3.9** 或更高版本
- pip（Python 包管理器）

#### 安装

```bash
# 从 PyPI 安装（推荐）
pip install repograph

# 安装并启用 Rich 美化输出（可选）
pip install repograph[rich]
```

#### 本地启动

```bash
# 1. 索引一个代码仓库
repograph index ./your-project

# 2. 查看仓库统计信息
repograph stats

# 3. 搜索函数
repograph query find-function parse

# 4. 查看函数调用图
repograph query call-graph main --depth 2

# 5. 进入交互式查询
repograph repl

# 6. 导出图谱
repograph export --format dot -o graph.dot
```

---

### 📖 详细使用指南

#### `repograph index` — 索引代码仓库

解析指定目录下的源代码文件，构建知识图谱并存储到 SQLite 数据库。

```bash
# 基本用法
repograph index ./my-project

# 禁用增量索引（全量重新解析）
repograph index ./my-project --no-incremental

# 显示详细进度信息
repograph index ./my-project -v

# 指定数据库路径
repograph index ./my-project --db /path/to/custom.db
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `path` | 代码仓库目录路径 | 必填 |
| `--no-incremental` | 禁用增量索引，全量重新解析 | 关闭 |
| `-v, --verbose` | 显示详细进度信息 | 关闭 |
| `--db` | SQLite 数据库文件路径 | `.repograph/graph.db` |

#### `repograph query` — 执行查询

对已索引的知识图谱执行各类查询操作。

```bash
# 按名称搜索函数（支持正则表达式）
repograph query find-function parse
repograph query find-function "^handle_.*"

# 按名称搜索类
repograph query find-class Parser

# 搜索任意代码实体（函数、类、变量等）
repograph query find build

# 查看文件导入关系
repograph query list-imports main.py

# 查看函数调用图（可指定深度）
repograph query call-graph main
repograph query call-graph main --depth 3

# 查看文件依赖关系
repograph query deps src/utils.py

# 查看仓库统计信息
repograph query stats

# 以 JSON 格式输出
repograph query find-function parse --json
```

| 查询类型 | 说明 | 示例 |
|----------|------|------|
| `find-function <pattern>` | 按名称/正则搜索函数 | `find-function parse` |
| `find-class <pattern>` | 按名称/正则搜索类 | `find-class Parser` |
| `find <pattern>` | 搜索任意代码实体 | `find build` |
| `list-imports <file>` | 查看文件导入关系 | `list-imports main.py` |
| `call-graph <func>` | 查看函数调用图 | `call-graph main` |
| `deps <file>` | 查看文件依赖关系 | `deps src/utils.py` |
| `stats` | 查看仓库统计信息 | `stats` |
| `export [json\|dict]` | 导出图谱数据 | `export json` |
| `help` | 查看帮助信息 | `help` |

#### `repograph repl` — 交互式查询

启动交互式 REPL 环境，支持 Tab 自动补全和命令历史记录。

```bash
# 启动 REPL
repograph repl
```

REPL 内置命令：

```
repograph> find-function parse
repograph> find-class Parser
repograph> call-graph main 2
repograph> deps src/utils.py
repograph> stats
repograph> help
repograph> quit
```

#### `repograph stats` — 仓库统计

显示已索引仓库的统计信息，包括文件数、函数数、类数、代码行数等。

```bash
repograph stats
```

#### `repograph export` — 导出图谱

将知识图谱导出为 JSON 或 Graphviz DOT 格式。

```bash
# 导出为 JSON
repograph export --format json -o output.json

# 导出为 Graphviz DOT（可用 graphviz 渲染为图片）
repograph export --format dot -o graph.dot
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--format` | 导出格式：`json` 或 `dot` | `json` |
| `-o, --output` | 输出文件路径 | `repograph_export.json` / `repograph_export.dot` |

#### `repograph clean` — 清理索引数据

清除所有已索引的数据。

```bash
# 仅清除索引数据（保留数据库文件）
repograph clean

# 清除索引数据并删除数据库文件
repograph clean --all
```

#### 典型使用场景

**场景一：快速了解陌生项目**

```bash
# 索引项目
repograph index ./new-project -v

# 查看项目概览
repograph stats

# 查找入口函数
repograph query find main

# 查看核心调用链
repograph query call-graph main --depth 3
```

**场景二：分析代码依赖关系**

```bash
# 查看某模块的依赖
repograph query deps src/core/engine.py

# 查看谁引用了某模块
repograph query list-imports src/core/engine.py

# 导出完整依赖图
repograph export --format dot -o deps.dot
```

**场景三：重构前的安全检查**

```bash
# 查找所有使用某函数的地方
repograph query find-function deprecated_api

# 追踪调用链，评估影响范围
repograph query call-graph deprecated_api --depth 5
```

---

### 💡 设计思路与迭代规划

#### 设计理念

RepoGraph 遵循以下核心设计原则：

1. **极简主义**：零外部必须依赖，安装即用，降低使用门槛
2. **渐进式复杂度**：简单场景一行命令搞定，复杂场景提供 REPL 深度探索
3. **增量优先**：通过文件哈希实现增量索引，避免重复劳动
4. **标准化存储**：使用 SQLite 作为存储后端，数据可移植、可查询、可集成

#### 技术选型原因

| 技术选择 | 原因 |
|----------|------|
| **Python 3.9+** | 语法简洁、标准库丰富、开发者基数大 |
| **SQLite3** | 零配置嵌入式数据库，无需额外服务，Python 内置支持 |
| **argparse** | Python 标准库，无额外依赖，功能完善 |
| **rich（可选）** | 终端美化库，安装简单，显著提升用户体验 |
| **Graphviz DOT** | 业界标准的图描述语言，生态成熟，可视化工具丰富 |

#### 后续功能迭代计划

- [ ] **Web 可视化界面**：提供浏览器端的图谱可视化探索
- [ ] **更多语言支持**：计划支持 C/C++、Ruby、PHP 等语言
- [ ] **Git 历史集成**：结合 Git 提交记录，追踪代码演进历史
- [ ] **复杂度分析**：添加圈复杂度、代码行数等质量指标
- [ ] **架构模式检测**：自动识别 MVC、微服务等架构模式
- [ ] **VS Code 插件**：提供 IDE 集成体验
- [ ] **CI/CD 集成**：支持在持续集成流程中自动生成代码报告

#### 社区贡献方向

我们欢迎社区参与以下方向的贡献：

- 新语言解析器的开发
- 查询引擎的性能优化
- 更多导出格式（如 Mermaid、PlantUML）
- 文档和教程的完善
- Bug 修复和测试用例补充

---

### 📦 打包与部署指南

#### 从 PyPI 安装（推荐）

```bash
pip install repograph
```

#### 从源码安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# 安装
pip install .
```

#### 开发模式安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# 以开发模式安装（代码修改后立即生效）
pip install -e .

# 安装开发依赖
pip install -e ".[dev]"
```

#### 验证安装

```bash
# 查看版本
repograph --version

# 查看帮助
repograph --help
```

---

### 🤝 贡献指南

我们非常欢迎并感谢每一位贡献者！无论是提交 Bug 报告、改进文档，还是贡献代码，都是对项目的宝贵支持。

#### 提交 Pull Request

1. **Fork** 本仓库到你的 GitHub 账号
2. 创建特性分支：`git checkout -b feature/your-feature-name`
3. 提交你的修改：`git commit -m "feat: add your feature description"`
4. 推送到远程分支：`git push origin feature/your-feature-name`
5. 提交 **Pull Request** 并详细描述你的改动

#### 提交信息规范

请使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

| 类型 | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat: add Rust language parser` |
| `fix` | Bug 修复 | `fix: resolve incremental index hash collision` |
| `docs` | 文档更新 | `docs: update README installation guide` |
| `test` | 测试相关 | `test: add edge case tests for query engine` |
| `refactor` | 代码重构 | `refactor: simplify graph builder logic` |
| `chore` | 构建/工具变更 | `chore: update CI configuration` |

#### Issue 反馈规则

提交 Issue 时，请尽量提供以下信息：

- **环境信息**：操作系统、Python 版本、RepoGraph 版本
- **复现步骤**：最小可复现的命令序列
- **期望行为**：你期望看到的结果
- **实际行为**：实际观察到的结果或错误信息
- **相关日志**：如有，请附上完整的错误输出

---

### 📄 开源协议说明

RepoGraph 基于 **MIT 协议** 开源。

> MIT License
>
> Copyright (c) 2024 CodeGraph-Lite Contributors
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**简单来说：**

- ✅ 你可以**自由使用**、**复制**、**修改**、**合并**、**发布**、**分发**、**再授权**和/或**销售**本软件
- ✅ 你可以将本软件**用于商业用途**
- ⚠️ 唯一的要求是：在所有副本或重要部分中保留版权声明和许可声明
- ⚠️ 本软件按"原样"提供，**不提供任何明示或暗示的保证**

---

<!-- lang-zh-tw -->

## 繁體中文

### 🎉 專案介紹

**RepoGraph** 是一款輕量級的程式碼倉庫知識圖譜生成與智慧查詢 CLI 工具。它能夠自動解析程式碼倉庫中的原始檔案，擷取函式、類別、匯入關係、呼叫鏈等結構化資訊，建構出完整的程式碼知識圖譜，並提供強大的命令列查詢能力。

#### 解決的用戶痛點

在日常開發工作中，我們經常面臨以下困境：

- **接手陌生專案時無從下手**：面對大量原始碼，難以快速理解整體架構和模組關係
- **程式碼依賴關係不清晰**：修改一處程式碼，不確定會影響哪些下游模組
- **函式呼叫鏈路追蹤困難**：排查 Bug 時需要層層追溯呼叫關係，效率低下
- **現有工具過於笨重**：LSP 伺服器配置複雜，IDE 全域搜尋功能有限，重型分析工具安裝依賴多

#### 自研差異化亮點

- **零外部必須依賴**：僅依賴 Python 標準庫（`sqlite3`、`argparse`、`os` 等），`pip install` 即可使用，無需安裝 Node.js、Java 執行期等額外環境
- **多語言支援**：一套工具同時支援 Python、JavaScript、TypeScript、Go、Rust、Java 六種主流程式語言
- **增量索引**：基於檔案 SHA256 雜湊的增量更新機制，只重新解析變更過的檔案，大幅提升重複索引效率
- **內建互動式 REPL**：提供類似資料庫客戶端的互動式查詢體驗，支援命令歷史和自動補全
- **Graphviz DOT 匯出**：一鍵將程式碼圖譜匯出為 DOT 格式，配合 Graphviz 視覺化生成精美的依賴關係圖

#### 靈感來源

RepoGraph 的靈感來源於對程式碼可理解性的追求——我們相信，好的工具應該讓開發者像瀏覽地圖一樣瀏覽程式碼倉庫。透過將程式碼結構轉化為圖譜，開發者可以直觀地看到模組間的關聯、追蹤呼叫鏈路、理解架構全貌，從而顯著提升程式碼閱讀和專案維護的效率。

---

### ✨ 核心特性

| 特性 | 說明 |
|------|------|
| 🌐 **多語言解析** | 支援 **Python / JavaScript / TypeScript / Go / Rust / Java** 六種主流語言 |
| 📊 **知識圖譜建構** | 自動擷取函式、類別、方法、變數、匯入等程式碼實體及其關係 |
| 🔍 **智慧查詢引擎** | 支援按名稱/正規表示式搜尋函式、類別，查看呼叫圖和依賴關係 |
| 💾 **SQLite 持久化** | 使用 SQLite3 儲存圖譜資料，輕量高效，無需額外資料庫服務 |
| ⚡ **增量索引** | 基於 SHA256 檔案雜湊，僅重新解析變更檔案，**秒級增量更新** |
| 🖥️ **互動式 REPL** | 內建命令列互動環境，支援 Tab 補全和命令歷史 |
| 📤 **多格式匯出** | 支援 **JSON** 和 **Graphviz DOT** 格式匯出 |
| 🎨 **Rich 美化輸出** | 可選安裝 `rich` 函式庫，獲得彩色終端輸出體驗 |
| 📦 **零外部依賴** | 核心功能僅依賴 Python 標準庫，**pip install 即用** |
| ✅ **89 個單元測試** | 全部通過，涵蓋解析、圖譜建構、查詢引擎等核心模組 |
| 🗂️ **智慧目錄過濾** | 自動跳過 `node_modules`、`venv`、`__pycache__`、`.git` 等非原始碼目錄 |

---

### 🚀 快速開始

#### 環境要求

- **Python 3.9** 或更高版本
- pip（Python 套件管理器）

#### 安裝

```bash
# 從 PyPI 安裝（推薦）
pip install repograph

# 安裝並啟用 Rich 美化輸出（可選）
pip install repograph[rich]
```

#### 本地啟動

```bash
# 1. 索引一個程式碼倉庫
repograph index ./your-project

# 2. 查看倉庫統計資訊
repograph stats

# 3. 搜尋函式
repograph query find-function parse

# 4. 查看函式呼叫圖
repograph query call-graph main --depth 2

# 5. 進入互動式查詢
repograph repl

# 6. 匯出圖譜
repograph export --format dot -o graph.dot
```

---

### 📖 詳細使用指南

#### `repograph index` — 索引程式碼倉庫

解析指定目錄下的原始碼檔案，建構知識圖譜並儲存到 SQLite 資料庫。

```bash
# 基本用法
repograph index ./my-project

# 停用增量索引（全量重新解析）
repograph index ./my-project --no-incremental

# 顯示詳細進度資訊
repograph index ./my-project -v

# 指定資料庫路徑
repograph index ./my-project --db /path/to/custom.db
```

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `path` | 程式碼倉庫目錄路徑 | 必填 |
| `--no-incremental` | 停用增量索引，全量重新解析 | 關閉 |
| `-v, --verbose` | 顯示詳細進度資訊 | 關閉 |
| `--db` | SQLite 資料庫檔案路徑 | `.repograph/graph.db` |

#### `repograph query` — 執行查詢

對已索引的知識圖譜執行各類查詢操作。

```bash
# 按名稱搜尋函式（支援正規表示式）
repograph query find-function parse
repograph query find-function "^handle_.*"

# 按名稱搜尋類別
repograph query find-class Parser

# 搜尋任意程式碼實體（函式、類別、變數等）
repograph query find build

# 查看檔案匯入關係
repograph query list-imports main.py

# 查看函式呼叫圖（可指定深度）
repograph query call-graph main
repograph query call-graph main --depth 3

# 查看檔案依賴關係
repograph query deps src/utils.py

# 查看倉庫統計資訊
repograph query stats

# 以 JSON 格式輸出
repograph query find-function parse --json
```

| 查詢類型 | 說明 | 範例 |
|----------|------|------|
| `find-function <pattern>` | 按名稱/正規表示式搜尋函式 | `find-function parse` |
| `find-class <pattern>` | 按名稱/正規表示式搜尋類別 | `find-class Parser` |
| `find <pattern>` | 搜尋任意程式碼實體 | `find build` |
| `list-imports <file>` | 查看檔案匯入關係 | `list-imports main.py` |
| `call-graph <func>` | 查看函式呼叫圖 | `call-graph main` |
| `deps <file>` | 查看檔案依賴關係 | `deps src/utils.py` |
| `stats` | 查看倉庫統計資訊 | `stats` |
| `export [json\|dict]` | 匯出圖譜資料 | `export json` |
| `help` | 查看幫助資訊 | `help` |

#### `repograph repl` — 互動式查詢

啟動互動式 REPL 環境，支援 Tab 自動補全和命令歷史記錄。

```bash
# 啟動 REPL
repograph repl
```

REPL 內建命令：

```
repograph> find-function parse
repograph> find-class Parser
repograph> call-graph main 2
repograph> deps src/utils.py
repograph> stats
repograph> help
repograph> quit
```

#### `repograph stats` — 倉庫統計

顯示已索引倉庫的統計資訊，包括檔案數、函式數、類別數、程式碼行數等。

```bash
repograph stats
```

#### `repograph export` — 匯出圖譜

將知識圖譜匯出為 JSON 或 Graphviz DOT 格式。

```bash
# 匯出為 JSON
repograph export --format json -o output.json

# 匯出為 Graphviz DOT（可用 graphviz 渲染為圖片）
repograph export --format dot -o graph.dot
```

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `--format` | 匯出格式：`json` 或 `dot` | `json` |
| `-o, --output` | 輸出檔案路徑 | `repograph_export.json` / `repograph_export.dot` |

#### `repograph clean` — 清理索引資料

清除所有已索引的資料。

```bash
# 僅清除索引資料（保留資料庫檔案）
repograph clean

# 清除索引資料並刪除資料庫檔案
repograph clean --all
```

#### 典型使用場景

**場景一：快速了解陌生專案**

```bash
# 索引專案
repograph index ./new-project -v

# 查看專案概覽
repograph stats

# 尋找入口函式
repograph query find main

# 查看核心呼叫鏈
repograph query call-graph main --depth 3
```

**場景二：分析程式碼依賴關係**

```bash
# 查看某模組的依賴
repograph query deps src/core/engine.py

# 查看誰引用了某模組
repograph query list-imports src/core/engine.py

# 匯出完整依賴圖
repograph export --format dot -o deps.dot
```

**場景三：重構前的安全檢查**

```bash
# 尋找所有使用某函式的地方
repograph query find-function deprecated_api

# 追蹤呼叫鏈，評估影響範圍
repograph query call-graph deprecated_api --depth 5
```

---

### 💡 設計思路與迭代規劃

#### 設計理念

RepoGraph 遵循以下核心設計原則：

1. **極簡主義**：零外部必須依賴，安裝即用，降低使用門檻
2. **漸進式複雜度**：簡單場景一行命令搞定，複雜場景提供 REPL 深度探索
3. **增量優先**：透過檔案雜湊實現增量索引，避免重複勞動
4. **標準化儲存**：使用 SQLite 作為儲存後端，資料可攜帶、可查詢、可整合

#### 技術選型原因

| 技術選擇 | 原因 |
|----------|------|
| **Python 3.9+** | 語法簡潔、標準庫豐富、開發者基數大 |
| **SQLite3** | 零配置嵌入式資料庫，無需額外服務，Python 內建支援 |
| **argparse** | Python 標準庫，無額外依賴，功能完善 |
| **rich（可選）** | 終端美化函式庫，安裝簡單，顯著提升使用者體驗 |
| **Graphviz DOT** | 業界標準的圖描述語言，生態成熟，視覺化工具豐富 |

#### 後續功能迭代計畫

- [ ] **Web 視覺化介面**：提供瀏覽器端的圖譜視覺化探索
- [ ] **更多語言支援**：計畫支援 C/C++、Ruby、PHP 等語言
- [ ] **Git 歷史整合**：結合 Git 提交記錄，追蹤程式碼演進歷史
- [ ] **複雜度分析**：新增圈複雜度、程式碼行數等品質指標
- [ ] **架構模式偵測**：自動識別 MVC、微服務等架構模式
- [ ] **VS Code 外掛**：提供 IDE 整合體驗
- [ ] **CI/CD 整合**：支援在持續整合流程中自動生成程式碼報告

#### 社群貢獻方向

我們歡迎社群參與以下方向的貢獻：

- 新語言解析器的開發
- 查詢引擎的效能最佳化
- 更多匯出格式（如 Mermaid、PlantUML）
- 文件和教學的完善
- Bug 修復和測試案例補充

---

### 📦 打包與部署指南

#### 從 PyPI 安裝（推薦）

```bash
pip install repograph
```

#### 從原始碼安裝

```bash
# 複製倉庫
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# 安裝
pip install .
```

#### 開發模式安裝

```bash
# 複製倉庫
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# 以開發模式安裝（程式碼修改後立即生效）
pip install -e .

# 安裝開發依賴
pip install -e ".[dev]"
```

#### 驗證安裝

```bash
# 查看版本
repograph --version

# 查看幫助
repograph --help
```

---

### 🤝 貢獻指南

我們非常歡迎並感謝每一位貢獻者！無論是提交 Bug 回報、改進文件，還是貢獻程式碼，都是對專案的寶貴支援。

#### 提交 Pull Request

1. **Fork** 本倉庫到你的 GitHub 帳號
2. 建立特性分支：`git checkout -b feature/your-feature-name`
3. 提交你的修改：`git commit -m "feat: add your feature description"`
4. 推送到遠端分支：`git push origin feature/your-feature-name`
5. 提交 **Pull Request** 並詳細描述你的改動

#### 提交資訊規範

請使用 [Conventional Commits](https://www.conventionalcommits.org/) 規範：

| 類型 | 說明 | 範例 |
|------|------|------|
| `feat` | 新功能 | `feat: add Rust language parser` |
| `fix` | Bug 修復 | `fix: resolve incremental index hash collision` |
| `docs` | 文件更新 | `docs: update README installation guide` |
| `test` | 測試相關 | `test: add edge case tests for query engine` |
| `refactor` | 程式碼重構 | `refactor: simplify graph builder logic` |
| `chore` | 建構/工具變更 | `chore: update CI configuration` |

#### Issue 回饋規則

提交 Issue 時，請盡量提供以下資訊：

- **環境資訊**：作業系統、Python 版本、RepoGraph 版本
- **重現步驟**：最小可重現的命令序列
- **期望行為**：你期望看到的結果
- **實際行為**：實際觀察到的結果或錯誤資訊
- **相關日誌**：如有，請附上完整的錯誤輸出

---

### 📄 開源協議說明

RepoGraph 基於 **MIT 協議** 開源。

> MIT License
>
> Copyright (c) 2024 CodeGraph-Lite Contributors
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**簡單來說：**

- ✅ 你可以**自由使用**、**複製**、**修改**、**合併**、**發布**、**分發**、**再授權**和/或**銷售**本軟體
- ✅ 你可以將本軟體**用於商業用途**
- ⚠️ 唯一的要求是：在所有副本或重要部分中保留著作權聲明和許可聲明
- ⚠️ 本軟體按「原樣」提供，**不提供任何明示或暗示的保證**

---

<!-- lang-en -->

## English

### 🎉 Introduction

**RepoGraph** is a lightweight code repository knowledge graph generator and intelligent query CLI tool. It automatically parses source files in a code repository, extracts structured information such as functions, classes, import relationships, and call chains, builds a complete code knowledge graph, and provides powerful command-line query capabilities.

#### Pain Points We Solve

In daily development work, we frequently face the following challenges:

- **Struggling with unfamiliar codebases**: When onboarding onto a new project, it's hard to quickly grasp the overall architecture and module relationships
- **Unclear code dependencies**: When modifying code in one place, it's uncertain which downstream modules will be affected
- **Difficult call chain tracing**: When debugging, you need to trace call relationships layer by layer, which is inefficient
- **Existing tools are too heavy**: LSP servers are complex to configure, IDE global search is limited, and heavy analysis tools require many dependencies

#### Differentiating Features

- **Zero required external dependencies**: Only depends on the Python standard library (`sqlite3`, `argparse`, `os`, etc.) -- just `pip install` and you're ready, no need for Node.js, Java runtime, or other environments
- **Multi-language support**: One tool supporting six mainstream programming languages: **Python, JavaScript, TypeScript, Go, Rust, and Java**
- **Incremental indexing**: SHA256 file hash-based incremental update mechanism that only re-parses changed files, dramatically improving re-indexing efficiency
- **Built-in interactive REPL**: Provides a database-client-like interactive query experience with command history and auto-completion
- **Graphviz DOT export**: One-click export of the code graph to DOT format, which can be visualized with Graphviz to produce beautiful dependency diagrams

#### Inspiration

RepoGraph was inspired by the pursuit of code comprehensibility -- we believe that good tools should let developers browse a code repository like exploring a map. By transforming code structure into a graph, developers can intuitively see relationships between modules, trace call chains, and understand the overall architecture, significantly improving code reading and project maintenance efficiency.

---

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🌐 **Multi-language Parsing** | Supports **Python / JavaScript / TypeScript / Go / Rust / Java** |
| 📊 **Knowledge Graph Construction** | Automatically extracts functions, classes, methods, variables, imports, and their relationships |
| 🔍 **Intelligent Query Engine** | Search functions and classes by name/regex, view call graphs and dependency relationships |
| 💾 **SQLite Persistence** | Uses SQLite3 for graph storage -- lightweight, efficient, no additional database service needed |
| ⚡ **Incremental Indexing** | SHA256 file hash-based, only re-parses changed files -- **sub-second incremental updates** |
| 🖥️ **Interactive REPL** | Built-in command-line interactive environment with Tab completion and command history |
| 📤 **Multi-format Export** | Supports **JSON** and **Graphviz DOT** export formats |
| 🎨 **Rich Enhanced Output** | Optional `rich` library for colorful terminal output |
| 📦 **Zero External Dependencies** | Core functionality relies solely on the Python standard library -- **pip install and go** |
| ✅ **89 Unit Tests** | All passing, covering parsing, graph construction, query engine, and other core modules |
| 🗂️ **Smart Directory Filtering** | Automatically skips `node_modules`, `venv`, `__pycache__`, `.git`, and other non-source directories |

---

### 🚀 Quick Start

#### Prerequisites

- **Python 3.9** or higher
- pip (Python package manager)

#### Installation

```bash
# Install from PyPI (recommended)
pip install repograph

# Install with Rich enhanced output (optional)
pip install repograph[rich]
```

#### Getting Started

```bash
# 1. Index a code repository
repograph index ./your-project

# 2. View repository statistics
repograph stats

# 3. Search for functions
repograph query find-function parse

# 4. View function call graph
repograph query call-graph main --depth 2

# 5. Start interactive query mode
repograph repl

# 6. Export the graph
repograph export --format dot -o graph.dot
```

---

### 📖 Detailed Usage Guide

#### `repograph index` — Index a Code Repository

Parses source code files in the specified directory, builds a knowledge graph, and stores it in a SQLite database.

```bash
# Basic usage
repograph index ./my-project

# Disable incremental indexing (full re-parse)
repograph index ./my-project --no-incremental

# Show detailed progress information
repograph index ./my-project -v

# Specify a custom database path
repograph index ./my-project --db /path/to/custom.db
```

| Parameter | Description | Default |
|-----------|-------------|---------|
| `path` | Path to the code repository directory | Required |
| `--no-incremental` | Disable incremental indexing, full re-parse | Off |
| `-v, --verbose` | Show detailed progress information | Off |
| `--db` | SQLite database file path | `.repograph/graph.db` |

#### `repograph query` — Execute Queries

Execute various queries against the indexed knowledge graph.

```bash
# Search functions by name (supports regex)
repograph query find-function parse
repograph query find-function "^handle_.*"

# Search classes by name
repograph query find-class Parser

# Search any code entity (functions, classes, variables, etc.)
repograph query find build

# View file import relationships
repograph query list-imports main.py

# View function call graph (with configurable depth)
repograph query call-graph main
repograph query call-graph main --depth 3

# View file dependency relationships
repograph query deps src/utils.py

# View repository statistics
repograph query stats

# Output in JSON format
repograph query find-function parse --json
```

| Query Type | Description | Example |
|------------|-------------|---------|
| `find-function <pattern>` | Find functions by name or regex | `find-function parse` |
| `find-class <pattern>` | Find classes by name or regex | `find-class Parser` |
| `find <pattern>` | Find any code entity | `find build` |
| `list-imports <file>` | List imports for a file | `list-imports main.py` |
| `call-graph <func>` | Show call graph for a function | `call-graph main` |
| `deps <file>` | Show dependency info for a file | `deps src/utils.py` |
| `stats` | Show repository statistics | `stats` |
| `export [json\|dict]` | Export graph data | `export json` |
| `help` | Show help information | `help` |

#### `repograph repl` — Interactive Query Mode

Start an interactive REPL session with Tab auto-completion and command history.

```bash
# Start REPL
repograph repl
```

Built-in REPL commands:

```
repograph> find-function parse
repograph> find-class Parser
repograph> call-graph main 2
repograph> deps src/utils.py
repograph> stats
repograph> help
repograph> quit
```

#### `repograph stats` — Repository Statistics

Display statistics about the indexed repository, including file count, function count, class count, lines of code, etc.

```bash
repograph stats
```

#### `repograph export` — Export the Graph

Export the knowledge graph to JSON or Graphviz DOT format.

```bash
# Export as JSON
repograph export --format json -o output.json

# Export as Graphviz DOT (can be rendered with graphviz)
repograph export --format dot -o graph.dot
```

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--format` | Export format: `json` or `dot` | `json` |
| `-o, --output` | Output file path | `repograph_export.json` / `repograph_export.dot` |

#### `repograph clean` — Clear Indexed Data

Remove all indexed data from the database.

```bash
# Clear indexed data only (keep database file)
repograph clean

# Clear indexed data and remove the database file
repograph clean --all
```

#### Typical Use Cases

**Use Case 1: Quickly Understanding an Unfamiliar Project**

```bash
# Index the project
repograph index ./new-project -v

# View project overview
repograph stats

# Find entry point functions
repograph query find main

# View core call chains
repograph query call-graph main --depth 3
```

**Use Case 2: Analyzing Code Dependencies**

```bash
# View dependencies of a module
repograph query deps src/core/engine.py

# See who imports a module
repograph query list-imports src/core/engine.py

# Export the complete dependency graph
repograph export --format dot -o deps.dot
```

**Use Case 3: Pre-Refactoring Safety Check**

```bash
# Find all usages of a function
repograph query find-function deprecated_api

# Trace the call chain to assess impact
repograph query call-graph deprecated_api --depth 5
```

---

### 💡 Design Philosophy & Roadmap

#### Design Principles

RepoGraph follows these core design principles:

1. **Minimalism**: Zero required external dependencies -- install and use immediately, lowering the barrier to entry
2. **Progressive Complexity**: Simple scenarios solved with a single command; complex scenarios explored via the REPL
3. **Incremental First**: File hash-based incremental indexing avoids redundant work
4. **Standardized Storage**: SQLite as the storage backend ensures data portability, queryability, and integrability

#### Technology Choices

| Choice | Rationale |
|--------|-----------|
| **Python 3.9+** | Clean syntax, rich standard library, large developer base |
| **SQLite3** | Zero-config embedded database, no additional service needed, built-in Python support |
| **argparse** | Python standard library, no extra dependencies, comprehensive functionality |
| **rich (optional)** | Terminal beautification library, simple installation, significantly improves UX |
| **Graphviz DOT** | Industry-standard graph description language, mature ecosystem, rich visualization tools |

#### Roadmap

- [ ] **Web Visualization Interface**: Browser-based graph visualization and exploration
- [ ] **More Language Support**: Planned support for C/C++, Ruby, PHP, and more
- [ ] **Git History Integration**: Combine with Git commit history to track code evolution
- [ ] **Complexity Analysis**: Add cyclomatic complexity, lines of code, and other quality metrics
- [ ] **Architecture Pattern Detection**: Automatically identify MVC, microservices, and other patterns
- [ ] **VS Code Extension**: Provide IDE integration
- [ ] **CI/CD Integration**: Support automatic code report generation in CI pipelines

#### Community Contribution Areas

We welcome community contributions in the following areas:

- Development of new language parsers
- Query engine performance optimization
- Additional export formats (e.g., Mermaid, PlantUML)
- Documentation and tutorial improvements
- Bug fixes and additional test cases

---

### 📦 Packaging & Deployment Guide

#### Install from PyPI (Recommended)

```bash
pip install repograph
```

#### Install from Source

```bash
# Clone the repository
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# Install
pip install .
```

#### Development Mode Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# Install in development mode (changes take effect immediately)
pip install -e .

# Install development dependencies
pip install -e ".[dev]"
```

#### Verify Installation

```bash
# Check version
repograph --version

# View help
repograph --help
```

---

### 🤝 Contributing Guide

We warmly welcome and appreciate every contributor! Whether it's submitting a bug report, improving documentation, or contributing code, your support is invaluable to the project.

#### Submitting a Pull Request

1. **Fork** this repository to your GitHub account
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m "feat: add your feature description"`
4. Push to the remote branch: `git push origin feature/your-feature-name`
5. Submit a **Pull Request** with a detailed description of your changes

#### Commit Message Convention

Please follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat: add Rust language parser` |
| `fix` | Bug fix | `fix: resolve incremental index hash collision` |
| `docs` | Documentation update | `docs: update README installation guide` |
| `test` | Test-related | `test: add edge case tests for query engine` |
| `refactor` | Code refactoring | `refactor: simplify graph builder logic` |
| `chore` | Build/tooling changes | `chore: update CI configuration` |

#### Issue Reporting Guidelines

When submitting an issue, please provide the following information:

- **Environment**: Operating system, Python version, RepoGraph version
- **Steps to Reproduce**: Minimal command sequence to reproduce the issue
- **Expected Behavior**: What you expected to happen
- **Actual Behavior**: What actually happened or the error message
- **Relevant Logs**: If available, please include the complete error output

---

### 📄 License

RepoGraph is released under the **MIT License**.

> MIT License
>
> Copyright (c) 2024 CodeGraph-Lite Contributors
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**In short:**

- ✅ You are free to **use**, **copy**, **modify**, **merge**, **publish**, **distribute**, **sublicense**, and/or **sell** copies of the Software
- ✅ You may use the Software for **commercial purposes**
- ⚠️ The only requirement is to retain the copyright notice and license in all copies or substantial portions
- ⚠️ The Software is provided "as is", **without warranty of any kind**

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/gitstq/RepoGraph">RepoGraph Contributors</a>
</p>
