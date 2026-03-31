from elasticsearch import Elasticsearch
import config


class ESClient:
    def __init__(self):
        kwargs = {
            "hosts": [config.ES_HOST],
            "verify_certs": config.ES_VERIFY_CERTS,
            "request_timeout": 30,
            "max_retries": 3,
            "retry_on_timeout": True,
        }
        if config.ES_USER and config.ES_PASSWORD:
            kwargs["basic_auth"] = (config.ES_USER, config.ES_PASSWORD)

        self._client = Elasticsearch(**kwargs)

    def get_mapping(self, index_pattern: str) -> dict:
        return self._client.indices.get_mapping(index=index_pattern).body

    def list_indices(self, pattern: str = "cowork-*") -> list[str]:
        response = self._client.cat.indices(index=pattern, h="index", format="json")
        return sorted(item["index"] for item in response.body)

    def execute_query(self, index: str, query: dict, size: int | None = None) -> dict:
        size = min(size or config.MAX_QUERY_RESULT_SIZE, 100)
        # query 래퍼가 없으면 자동으로 감싸기
        if "query" not in query and "aggs" not in query and "aggregations" not in query:
            body = {"query": query}
        else:
            body = {**query}
        if "aggs" not in body and "aggregations" not in body:
            body["size"] = size
        return self._client.search(index=index, body=body).body

    def ping(self) -> bool:
        return self._client.ping()
