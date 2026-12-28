# Intel CPU 核心數格式化檢查報告

**型號**: Intel® Core™ Ultra 5 Processor 225

**CpuId**: 241070


## 原始核心數欄位


| 欄位名稱 | 原始值 |

| :--- | :--- |

| # of Performance-cores | 6 |

| # of Efficient-cores | 4 |

| # of Low Power Efficient-cores | 0 |


## 格式化結果


**核心數顯示**: `6P+4E`


### 格式化邏輯說明:

- P-Cores (Performance-cores): 效能核心

- E-Cores (Efficient-cores): 省電核心

- LP-Cores (Low Power Efficient-cores): 低功耗省電核心

- 當 LP-Cores = 0 時不顯示

- 最終格式: `6P+4E`


## spec_utils.py 修改摘要


已新增以下欄位至 SCHEMA_39:

- `p_cores`: Performance-cores 數量

- `e_cores`: Efficient-cores 數量

- `lp_cores`: Low Power Efficient-cores 數量


已新增函數 `format_core_count(p_cores, e_cores, lp_cores)`:

```python

def format_core_count(p_cores, e_cores, lp_cores):

    """格式化核心數顯示：6P+4E (LP=0 時不顯示)"""

    parts = []

    if p_cores and p_cores > 0:

        parts.append(f"{p_cores}P")

    if e_cores and e_cores > 0:

        parts.append(f"{e_cores}E")

    if lp_cores and lp_cores > 0:

        parts.append(f"{lp_cores}LP")

    return "+".join(parts) if parts else None

```
