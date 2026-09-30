import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict

from constants import ADJUSTMENT_KEY_MAPPING


def _extract_adjustment_amount(result):
    return float(result.get("adjustment", result.get("调整金额", 0)) or 0)


def summarize_tax_results(tax_results):
    vat_amount = float(tax_results.get("增值税", {}).get("应纳增值税额", 0) or 0)
    surcharge_amount = float(tax_results.get("附加税", {}).get("附加税合计", 0) or 0)
    income_tax_amount = float(tax_results.get("企业所得税", {}).get("应纳税额", 0) or 0)
    stamp_duty_amount = float(tax_results.get("印花税", {}).get("stamp_duty", 0) or 0)
    dpf_amount = float(tax_results.get("残保金", {}).get("guarantee_fund", 0) or 0)
    return {
        "vat": vat_amount,
        "surcharge": surcharge_amount,
        "income_tax": income_tax_amount,
        "stamp_duty": stamp_duty_amount,
        "dpf": dpf_amount,
        "total": vat_amount + surcharge_amount + income_tax_amount + stamp_duty_amount + dpf_amount,
    }


def _sanitize_trace_value(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _sanitize_trace_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize_trace_value(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _summarize_value_for_trace(value):
    if isinstance(value, dict):
        return f"dict[{len(value)}]"
    if isinstance(value, list):
        return f"list[{len(value)}]"
    return value


def _build_trace_diff(before, after):
    diff_items = []
    before = before or {}
    after = after or {}
    for key in sorted(set(before) | set(after)):
        before_value = before.get(key)
        after_value = after.get(key)
        if before_value != after_value:
            diff_items.append({
                "field": key,
                "before": _summarize_value_for_trace(_sanitize_trace_value(before_value)),
                "after": _summarize_value_for_trace(_sanitize_trace_value(after_value)),
            })
    return diff_items


def _append_trace_event(trace_data, stage, payload=None, message=None):
    trace_data["events"].append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "stage": stage,
        "message": message or "",
        "payload": _sanitize_trace_value(payload or {}),
    })


def _append_issue(trace_data, severity, title, detail, stage=None):
    trace_data["issues"].append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "severity": severity,
        "title": title,
        "detail": detail,
        "stage": stage or "",
    })


def _write_workflow_trace_files(trace_data, trace_dir: Path, timestamp: str):
    trace_dir.mkdir(parents=True, exist_ok=True)
    json_path = trace_dir / f"运行追踪_{timestamp}.json"
    markdown_path = trace_dir / f"运行追踪_{timestamp}.md"
    json_path.write_text(
        json.dumps(_sanitize_trace_value(trace_data), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    markdown_lines = [
        "# 运行追踪记录", "",
        f"- 开始时间: {trace_data.get('started_at', '-')}",
        f"- 结束时间: {trace_data.get('finished_at', '-')}",
        f"- 输入文件: {trace_data.get('input_file', '-')}",
        f"- 模板文件: {trace_data.get('template_file', '-')}",
        f"- 企业类型: {trace_data.get('company_type', '-')}",
        f"- 区域: {trace_data.get('region', '-')}",
        "", "## 阶段记录", "",
    ]
    for event in trace_data.get("events", []):
        markdown_lines.append(
            f"- [{event['timestamp']}] `{event['stage']}` {event.get('message', '')}".rstrip()
        )
        payload = event.get("payload") or {}
        for key, value in payload.items():
            markdown_lines.append(f"  - {key}: {value}")
    markdown_lines.extend(["", "## 预警与 Bug 记录", ""])
    issues = trace_data.get("issues", [])
    if issues:
        for issue in issues:
            markdown_lines.append(f"- [{issue['severity']}] {issue['title']} ({issue.get('stage') or 'general'})")
            markdown_lines.append(f"  - {issue['detail']}")
    else:
        markdown_lines.append("- 本次运行未捕获异常。")
    markdown_lines.extend(["", "## 单元格写入变化", ""])
    worksheet_changes = trace_data.get("worksheet_changes", [])
    if worksheet_changes:
        markdown_lines.append("| 工作表 | 单元格 | 原值 | 新值 | 来源 |")
        markdown_lines.append("| --- | --- | --- | --- | --- |")
        for change in worksheet_changes:
            markdown_lines.append(
                "| {sheet} | {cell} | {old} | {new} | {source} |".format(
                    sheet=change.get("sheet_name", ""),
                    cell=change.get("cell", ""),
                    old=str(change.get("old_value", "")).replace("|", "/"),
                    new=str(change.get("new_value", "")).replace("|", "/"),
                    source=change.get("source", ""),
                )
            )
    else:
        markdown_lines.append("- 未记录到单元格变更。")
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {"json": str(json_path), "markdown": str(markdown_path)}


def _build_worksheet_tax_payload(tax_results):
    vat_result = tax_results.get("增值税", {})
    surcharge_result = tax_results.get("附加税", {})
    income_tax_result = tax_results.get("企业所得税", {})
    summary = summarize_tax_results(tax_results)
    return {
        "vat": {
            "output_tax": vat_result.get("销项税额", 0),
            "input_tax": vat_result.get("进项税额", 0),
            "vat_payable": vat_result.get("应纳增值税额", 0),
        },
        "surcharges": {
            "urban_construction_tax": surcharge_result.get("城市维护建设税", 0),
            "urban_construction_rate": surcharge_result.get("城建税率", 0),
            "education_surcharge": surcharge_result.get("教育费附加", 0),
            "local_education_surcharge": surcharge_result.get("地方教育附加", 0),
            "total_surcharge": surcharge_result.get("附加税合计", 0),
        },
        "income_tax": {
            "taxable_income": income_tax_result.get("应纳税所得额", 0),
            "tax_amount": income_tax_result.get("应纳税额", 0),
            "effective_rate": income_tax_result.get("实际税负", income_tax_result.get("适用税率", 0)),
        },
        "total_tax": summary["total"],
    }


def _build_worksheet_adjustment_payload(adjustment_results):
    payload = {}
    for display_name, result in adjustment_results.items():
        item_key = ADJUSTMENT_KEY_MAPPING.get(display_name)
        if item_key:
            payload[item_key] = result
    total_adjustment = sum(
        _extract_adjustment_amount(result) for result in adjustment_results.values()
    )
    payload["summary"] = {
        "total_adjustment": total_adjustment,
        "adjustment_type": "调增" if total_adjustment < 0 else "调减",
    }
    return payload


def _parse_ratio_text(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text == "免征":
        return 0.0
    if text.endswith("‰"):
        return float(text[:-1]) / 1000
    if text.endswith("%"):
        return float(text[:-1]) / 100
    return float(text)


def _set_nested_value(data, path, value):
    current = data
    for key in path[:-1]:
        current = current[key]
    current[path[-1]] = value


def _apply_tax_config_overrides(config_data, overrides):
    from constants import TAX_OVERRIDE_PATHS
    for label, raw_value in overrides.items():
        path = TAX_OVERRIDE_PATHS.get(label)
        if not path:
            continue
        parsed_value = _parse_ratio_text(raw_value)
        if parsed_value is None:
            continue
        _set_nested_value(config_data, path, parsed_value)
