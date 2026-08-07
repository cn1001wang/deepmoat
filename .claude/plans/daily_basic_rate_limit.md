# Fix: `daily_basic` 触发 Tushare 1次/小时 限频导致同步崩溃

## 根因
1. Tushare 对该 token 的 `daily_basic` 接口限制为 **1次/小时**（由积分等级决定，代码无法改变）。
2. `daily_basic_limiter = RateLimiter(max_calls=180, period=60)`（`tushare_service.py:123`）配置错误，允许 180次/分钟，从不限速，与真实 1次/小时 完全不符。
3. `fetch_today_daily_basic`（`tushare_service.py:126`）调用 `pro.daily_basic(...)` 时**无任何重试**。服务器返回限频异常后直接冒泡到 `run()`，CLI 崩溃。
   - 对照：`sync_fina_mainbz` 已有成熟模式（`is_tushare_rate_limit_error` + `time.sleep`，`sync.py:285,328`），但 `daily_basic` 路径未采用。
4. 本次运行在第 1 次调用就失败，是因为本小时内配额已被上一次运行消耗；且 6 天循环（20260727–20260802）需 6 次调用，本就无法塞进 1次/小时。

## 行为影响（需用户知晓）
- 1次/小时 是服务器硬限制。修复后 6 天同步将耗时 **约 6 小时**（进程在调用间睡眠等待配额恢复），不再崩溃、最终能跑完。
- 唯一能加快的途径是提升 Tushare 积分等级；代码层面无法绕过。
- `page_size=6000` 已使每个交易日恰好 1 次调用（A股约 5000 只 < 6000），无需改动分页。

## 改动方案（3 个文件）

### 1. `app/utils/tushare_utils.py` — 提取共享的限频判断
将 `sync.py:285` 的 `is_tushare_rate_limit_error(exc)` 上移到 utils 层（最低层，service 与 worker 均可 import），消除重复、避免 service 反向依赖 worker。

```python
def is_tushare_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc)
    return "频率超限" in msg or "频次" in msg or "rate limit" in msg.lower()
```

### 2. `app/worker/sync.py` — 改用 import
- 删除本地 `is_tushare_rate_limit_error` 定义（第 285-287 行）。
- 在 `from app.utils.tushare_utils import fetch_paginated` 同处增加 `is_tushare_rate_limit_error` 的 import。
- 现有 `sync_fina_mainbz` 调用点（第 328 行）保持不变。

### 3. `app/service/tushare_service.py` — 修正限速 + 增加重试
- 修正限速器：
  ```python
  # daily_basic 服务器限制为 1次/小时；按滑动窗口 1/3600s 预留节流。
  daily_basic_limiter = RateLimiter(max_calls=1, period=3600)
  ```
- `fetch_today_daily_basic` 增加重试循环：捕获限频异常后，等待一个完整窗口（3600s + 60s 余量）再重试，最多 3 次；非限频异常立即抛出。
  ```python
  def fetch_today_daily_basic(trade_date=None, offset=0, limit=6000):
      if trade_date is None:
          trade_date = datetime.now().strftime("%Y%m%d")
      max_retries = 3
      for attempt in range(1, max_retries + 1):
          daily_basic_limiter.acquire()
          try:
              return pro.daily_basic(trade_date=trade_date, offset=offset, limit=limit)
          except Exception as e:
              if attempt < max_retries and is_tushare_rate_limit_error(e):
                  wait_s = 3600 + 60  # 一个完整滑动窗口 + 余量
                  logging.warning(
                      "daily_basic 触发限频（%s），%ds 后重试（第 %s/%s 次）",
                      e, wait_s, attempt, max_retries,
                  )
                  time.sleep(wait_s)
                  continue
              raise
  ```
  - 需新增 `import time` 与 `import logging`（当前文件未引入），并从 `tushare_utils` import `is_tushare_rate_limit_error`。

## 两个调用点均覆盖
`sync_daily_basic_range`（sync.py:561）与 `sync_daily_basic_dates`（sync.py:606）都经由 `fetch_today_daily_basic` -> `fetch_paginated`，重试落在 service 层即可同时保护二者，无需改动 worker。

## 验证
- `python -m app.worker.sync --daily --daily_start_date 20260802 --daily_end_date 20260802` 单日同步：成功返回，不再崩溃。
- 触发限频时日志应出现 "daily_basic 触发限频... 3660s 后重试"，进程等待后重试成功。
- 回归：`sync_fina_mainbz` 行为不变（仍用同一 `is_tushare_rate_limit_error`）。
