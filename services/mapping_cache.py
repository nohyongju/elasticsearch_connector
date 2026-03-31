import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

import config
from services.es_client import ESClient

logger = logging.getLogger(__name__)


class MappingCache:
    def __init__(self, es_client: ESClient):
        self._es = es_client
        self._cache: dict[str, str] = {}  # key: env, value: 포맷된 컨텍스트 문자열
        self._loaded = False

    def load_all_environments(self):
        logger.info("매핑 캐시 로딩 시작...")
        indices = self._es.list_indices("cowork-*")

        env_indices: dict[str, list[str]] = {env: [] for env in config.ENVIRONMENTS}
        for idx in indices:
            for env in config.ENVIRONMENTS:
                if idx.startswith(f"cowork-{env}_"):
                    env_indices[env].append(idx)
                    break

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {
                executor.submit(self._load_env_mapping, env, idx_list): env
                for env, idx_list in env_indices.items()
                if idx_list
            }
            for future in as_completed(futures):
                env = futures[future]
                try:
                    future.result()
                    logger.info(f"[{env}] 매핑 로드 완료")
                except Exception as e:
                    logger.error(f"[{env}] 매핑 로드 실패: {e}")

        self._loaded = True
        logger.info("매핑 캐시 로딩 완료")

    def _load_env_mapping(self, env: str, indices: list[str]):
        lines = []
        for index in sorted(indices):
            try:
                mapping = self._es.get_mapping(index)
                properties = mapping.get(index, {}).get("mappings", {}).get("properties", {})
                fields = _flatten_mapping(properties)
                if fields:
                    lines.append(f"[Index: {index}]")
                    lines.append("Fields:")
                    for field_name, field_type, is_nested_child in fields:
                        prefix = "  (nested) " if is_nested_child else "  "
                        lines.append(f"{prefix}- {field_name} ({field_type})")
                    lines.append("")
            except Exception as e:
                logger.warning(f"매핑 조회 실패 [{index}]: {e}")
        self._cache[env] = "\n".join(lines)

    def get_context_for_env(self, env: str) -> str:
        if not self._loaded:
            return "(매핑 로딩 중...)"
        return self._cache.get(env, f"(환경 '{env}'의 매핑 정보 없음)")

    @property
    def is_loaded(self) -> bool:
        return self._loaded


def _flatten_mapping(
    properties: dict,
    prefix: str = "",
    depth: int = 0,
    in_nested: bool = False,
) -> list[tuple[str, str, bool]]:
    """(field_name, field_type, is_nested_child) 튜플 리스트 반환"""
    if depth > 3:
        return []
    result = []
    for field_name, field_info in properties.items():
        full_name = f"{field_name}" if not prefix else f"{prefix}.{field_name}"
        field_type = field_info.get("type", "nested" if "properties" in field_info else "object")
        is_nested = field_type == "nested"
        result.append((full_name, field_type, in_nested))
        if "properties" in field_info:
            result.extend(_flatten_mapping(
                field_info["properties"],
                full_name,
                depth + 1,
                in_nested=in_nested or is_nested,
            ))
    return result
