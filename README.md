# DeepMoat - 深度护城河价值选取器

> **“知价值之本，行投资之真。”**
> 
> DeepMoat 是一款基于 **FastAPI** 和 **阳明心学** 哲学构建的高性能基本面分析工具。它借鉴 **Morningstar (晨星)** 的护城河评级逻辑，利用 **Tushare** 财经数据，帮助投资者在浩瀚星空中定位具有深度竞争壁垒的价值标的。

---

DeepMoat 认为，数据不只是数字，而是企业经营的“良知”体现。

- 格物：深度清洗 财报 每一行原始数据。

- 致知：通过 ROIC > WACC 等指标提炼核心价值。

- 诚意：排除虚假利润，回归现金流本质。

---

## 🌟 核心特性

* **知行合一 (Unity of Knowing & Acting)**：拒绝短线情绪，基于严密的财务逻辑（ROIC、自由现金流等）进行选股决策。
* **深层护城河引擎 (Deep Moat Engine)**：内置 5 大护城河量化模型，穿透资产负债表与利润表。
* **现代技术栈**：使用 `uv` 进行极致的依赖管理，`FastAPI` 提供异步响应，`Pandas` 进行高性能数据清洗。
* **智能评级系统**：智能评级，对企业进行“宽护城河”与“窄护城河”自动分类。

## 🏗️ 目录架构

```text
app/
├── api/          # 接口层 (基于 FastAPI)
├── core/         # 核心配置 (心学逻辑与参数)
├── db/           # 数据库持久化 (PostgreSQL)
├── models/       # SQLAlchemy 领域模型
├── schemas/      # Pydantic 响应模型
├── services/     # Moat Engine (核心计算逻辑)
└── crud/         # 数据库增删改查

## 启动

```bash
python -m venv .venv
.venv\Scripts\activate.bat
uv sync
```

```bash
uvicorn app.main --host 0.0.0.0 --port 8000 --reload
```


```bash
python app.worker.sync.py --xxx
uv run python -m app.worker.sync --daily
```

财务三表增量同步
uv run python -m app.worker.sync --finance --workers 1
财务三表完全覆盖同步（删除旧 income/balancesheet/cashflow 后重拉）
uv run python -m app.worker.sync --finance --finance_overwrite --workers 1

低积分推荐（先按关注股票跑）
uv run python -m app.worker.sync --fina_mainbz --mainbz_ts_codes 600600.SH,000001.SZ --mainbz_types P,D --workers 1
全市场增量（跳过已存在）
uv run python -m app.worker.sync --fina_mainbz --mainbz_types P,D --workers 1
全市场强制重刷（最耗积分，不建议频繁）
uv run python -m app.worker.sync --fina_mainbz --mainbz_types P,D,I --workers 1 --fina_mainbz_force

## scripts 说明

`scripts/` 目录里现在同时存在临时核查脚本、数据筛选脚本、报告生成脚本和浏览器控制台脚本。为了避免“文件名看不出用途”，约定如下：

- 新脚本优先使用中文或中文主语义命名，例如：`查询主营业务近五年.py`、`筛选低估值A股.py`
- 每个脚本文件开头必须补一段中文说明，至少写清楚“作用”和“适用场景”
- 能复用的脚本尽量参数化；一次性实验脚本也至少要说明它是给哪只股票、哪个专项问题服务的

当前脚本用途示例：

- `scripts/查询主营业务近五年.py`：按产品关键字查询 `fina_mainbz` 近五年数据，输出收入、利润、成本、毛利率、同比和 CAGR
- `scripts/screen_low_valuation_a_share.py`：筛选低估值 A 股候选池
- `scripts/filter_high_growth_from_shortlist.py`：从候选池里再筛高增长股票
- `scripts/quality_check_report.py`：单票财务质量检查
- `scripts/analyze_stock_report.py`：生成单票结构化分析报告
- `scripts/analysis_dialogue_report.py`：生成对话式长篇公司分析报告
- `scripts/peer_snapshot.py`：生成简版同业快照
- `scripts/check_sungrow_q4.py`：专项核对阳光电源四季度数据
- `scripts/fetch_api_000513.py`：调试本地股票详情接口
- `scripts/富途牛牛脚本.js`：在富途网页抓取财务表 JSON
- `scripts/东方财富脚本.js`：在东方财富网页导出 CSV

示例：

```bash
uv run python scripts/查询主营业务近五年.py --keyword 储能系统
uv run python scripts/查询主营业务近五年.py --keyword 光伏逆变器
uv run python scripts/quality_check_report.py 600036.SH
uv run python scripts/peer_snapshot.py 招商银行
```


## 本机研究工作台

使用 Node >= 22.12 与 uv。启动本机前后端（独立覆盖部署 `.env` 的 production 模式，不修改 `.env`）：

```bash
bash scripts/dev.sh
```

打开 `http://localhost:5100/`，名称/代码/拼音搜索直接进入财务研究与本地报告。

- `/stock/<ts_code>/income`：融合财务卡片、每图解读、已有报告与盈利情景估值；旧 `/card` 自动跳转。
- `/compare`：最多 5 家公司，以共同完整年报期比较。
- `/methodology`：个人投资体系与参考方法的工具化清单，详见 [研究工作台方法论](docs/研究工作台方法论.md)。
- `/StockList`：基础列表先显示，近 10 年趋势按需加载；15 分钟 IndexedDB 缓存并标注时间，可主动更新。
- `/sync`：本机开发环境启动日常/全量同步，持久日志在 `logs/sync_jobs/`。后台进程沿用后端 Python 环境，不接受任意命令。全量使用 `scripts/sync_all.sh` 的默认模块与单线程配置。

网页同步仅接受本机客户端及允许的 localhost 来源，production 模式关闭此功能。若分别启动服务，请在后端启动时设置 `ENVIRONMENT=development`；命令行同步与网页任务不要同时运行。命令正常退出不保证每只股票都同步成功，需检查末尾日志。
