import json


MAX_SLACK_MESSAGE = 3800
MAX_DISPLAY_HITS = 5


def format_execution_result(index: str, query: dict, result: dict) -> str:
    query_str = json.dumps(query, ensure_ascii=False, indent=2)
    hits_data = result.get("hits", {})
    total = hits_data.get("total", {})
    total_value = total.get("value", 0) if isinstance(total, dict) else total
    took_ms = result.get("took", 0)

    hits = hits_data.get("hits", [])
    aggregations = result.get("aggregations")

    lines = [
        f"*대상 인덱스:* `{index}`",
        f"*실행 쿼리:*\n```json\n{query_str}\n```",
        f"*결과:* 총 {total_value}건 ({took_ms}ms)",
    ]

    if aggregations:
        agg_str = json.dumps(aggregations, ensure_ascii=False, indent=2)
        lines.append(f"*집계 결과:*\n```json\n{agg_str}\n```")
    elif hits:
        lines.append(f"--- 상위 {min(len(hits), MAX_DISPLAY_HITS)}건 ---")
        for i, hit in enumerate(hits[:MAX_DISPLAY_HITS], 1):
            source = hit.get("_source", {})
            fields_str = " | ".join(f"{k}={v}" for k, v in list(source.items())[:5])
            lines.append(f"{i}. {fields_str}")
        if len(hits) > MAX_DISPLAY_HITS:
            lines.append(f"_...외 {len(hits) - MAX_DISPLAY_HITS}건 더 있음_")

    return _truncate("\n".join(lines))


def format_error(error_msg: str) -> str:
    return f":x: 오류가 발생했습니다:\n```{error_msg}```"


def _truncate(text: str) -> str:
    if len(text) <= MAX_SLACK_MESSAGE:
        return text
    return text[:MAX_SLACK_MESSAGE] + "\n_...(결과가 너무 길어 잘렸습니다)_"
