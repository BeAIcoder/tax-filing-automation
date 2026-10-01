# 化石副本声明（2026-10-01，架构治理 P1-6/U-1；R-4 事实修正）

**本目录原为 2026-05-09 的 tax_core 历史快照（扁平旧结构），现存文件已全部改写为指向权威源 `tax_core` 的转发 shim；已废弃，禁止新增引用。**

## 证据（2026-10-01 实测，R-4 复核修正）

- 全仓 grep：无任何 .py 导入 APK/core；但**本目录（自动化工具/core）存在活代码引用**——`gui/services/data_manager.py:215` 有 `from core.exceptions import ValidationError`，`tests/conftest.py:10-21` 及 11 个 test_*.py 经 `from core.` 短路径导入（conftest 将 自动化工具 目录插入 sys.path）。本目录实为**活代码依赖的转发层**，不是纯化石。v6.2 泛用版 `app_paths.py` 中的“自动化工具”指其自身部署目录名，不是本副本。
- 现存文件实为 **1~31 行的转发 shim**（如 `tax_calculator.py:1` 仅一行 `from tax_core.calculators.tax_calculator import TaxCalculator`），**逻辑漂移为零**；此前“快照漂移 844~1,272 行/文件”系对文件体积差的误读。
- `scripts/integrity_baseline.json` 曾引用本副本（自动化工具/core 12 处，两副本合计 23 处），但无任何代码读取该基线（休眠产物）。
- 权威源同步治理：`税金底稿/sync_tax_core.py`（`--check` 实测通过），本副本**有意不纳入**其治理范围（结构不同，纳入必然误报漂移）。

## 如需复苏本副本承载的功能

按权威源重新派生，不要手工合并本目录：
1. 改 `税金底稿自动填报/tax_core`（唯一权威源）；
2. 参照 `sync_tax_core.py` 的前缀重写模式为消费方生成新副本；
3. 同步更新或清理 `scripts/integrity_baseline.json`。

## 删除选项

本目录删除属不可逆操作，需用户明确批准。**删除前置条件：本目录承担 `from core.` 短路径转发，须先将 `gui/services/data_manager.py:215` 与 `tests/`（conftest.py + 11 个 test_*.py）的导入改为权威源 `tax_core.` 全路径**，并连带处理 `scripts/integrity_baseline.json` 的 12 处引用（两副本合计 23 处）。当前建议：保留声明、维持现状。
