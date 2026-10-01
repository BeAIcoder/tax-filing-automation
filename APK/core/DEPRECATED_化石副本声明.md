# 化石副本声明（2026-10-01，架构治理 P1-6/U-1）

**本目录是 2026-05-09 的 tax_core 历史快照（扁平旧结构），已废弃，禁止作为计算逻辑引用。**

## 证据（2026-10-01 实测）

- 全仓 grep：**无任何 .py 导入 APK/core 或 自动化工具/core**；v6.2 泛用版 `app_paths.py` 中的“自动化工具”指其自身部署目录名，不是本副本。
- 本副本为权威源重构前的扁平结构（`config_manager.py`、`enterprise_income_tax_system.py` 等顶层文件），权威源 `税金底稿自动填报/tax_core` 已演进为 `calculators/` + `config/` 新结构，两边 diff -rq 差异 17~18 项。
- `scripts/integrity_baseline.json` 曾引用本副本（41 处），但无任何代码读取该基线（休眠产物）。
- 权威源同步治理：`税金底稿/sync_tax_core.py`（`--check` 实测通过），本副本**有意不纳入**其治理范围（结构不同，纳入必然误报漂移）。

## 如需复苏本副本承载的功能

按权威源重新派生，不要手工合并本目录：
1. 改 `税金底稿自动填报/tax_core`（唯一权威源）；
2. 参照 `sync_tax_core.py` 的前缀重写模式为消费方生成新副本；
3. 同步更新或清理 `scripts/integrity_baseline.json`。

## 删除选项

本目录删除属不可逆操作，需用户明确批准；批准时须连带处理 `scripts/integrity_baseline.json` 的 41 处引用。当前建议：保留 declarations、维持现状。
