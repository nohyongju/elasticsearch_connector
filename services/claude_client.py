import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta

from openai import OpenAI

import config
from prompts.system_prompt import SYSTEM_PROMPT_TEMPLATE
from services.mapping_cache import MappingCache
from utils.intent import extract_env_from_text
from utils.exceptions import IrrelevantRequestError

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    index: str
    query: dict


MAX_HISTORY = 10  # 스레드당 최대 보관 메시지 수


class ClaudeClient:
    def __init__(self, mapping_cache: MappingCache):
        self._client = OpenAI(api_key=config.OPENAI_API_KEY)
        self._mapping_cache = mapping_cache
        self._history: dict[str, list[dict]] = {}  # key: thread_ts

    def extract_env(self, user_message: str, thread_ts: str) -> str:
        # 스레드 히스토리에서 환경이 언급된 적 있으면 재사용
        env = extract_env_from_text(user_message)
        if env == config.DEFAULT_ENV:
            for msg in self._history.get(thread_ts, []):
                detected = extract_env_from_text(msg.get("content", ""))
                if detected != config.DEFAULT_ENV:
                    return detected
        return env

    def generate_query(self, user_message: str, env: str, thread_ts: str) -> QueryResult:
        mapping_context = self._mapping_cache.get_context_for_env(env)
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            env=env,
            mapping_context=mapping_context,
            **_kst_timestamps(),
        )

        history = self._history.get(thread_ts, [])
        messages = [
            {"role": "system", "content": system_prompt},
            *history,
            {"role": "user", "content": user_message},
        ]

        response = self._client.chat.completions.create(
            model=config.OPENAI_MODEL,
            max_tokens=2000,
            messages=messages,
        )

        raw = response.choices[0].message.content.strip()
        parsed = _extract_json(raw)

        if parsed.get("type") == "irrelevant":
            # 잡담도 히스토리에 저장
            self._append_history(thread_ts, user_message, raw)
            raise IrrelevantRequestError()

        self._append_history(thread_ts, user_message, raw)
        return QueryResult(index=parsed["index"], query=parsed["query"])

    def record_result(self, thread_ts: str, index: str, total: int):
        """ES 실행 결과를 히스토리에 추가 (assistant 마지막 메시지에 append)"""
        if thread_ts in self._history and self._history[thread_ts]:
            last = self._history[thread_ts][-1]
            if last["role"] == "assistant":
                last["content"] += f"\n[실행 결과: {index} 에서 총 {total}건 반환]"

    def _append_history(self, thread_ts: str, user_msg: str, assistant_msg: str):
        if thread_ts not in self._history:
            self._history[thread_ts] = []
        self._history[thread_ts].append({"role": "user", "content": user_msg})
        self._history[thread_ts].append({"role": "assistant", "content": assistant_msg})
        # 최대 개수 초과 시 오래된 것부터 제거
        if len(self._history[thread_ts]) > MAX_HISTORY * 2:
            self._history[thread_ts] = self._history[thread_ts][-MAX_HISTORY * 2:]


def _kst_timestamps() -> dict:
    KST = timezone(timedelta(hours=9))
    now = datetime.now(KST)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = now.replace(hour=23, minute=59, second=59, microsecond=999000)
    return {
        "now_ms": int(now.timestamp() * 1000),
        "today_start_ms": int(today_start.timestamp() * 1000),
        "today_end_ms": int(today_end.timestamp() * 1000),
    }


def _extract_json(text: str) -> dict:
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if match:
        text = match.group(1)
    return json.loads(text)
