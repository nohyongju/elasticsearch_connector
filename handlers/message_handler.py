import logging

from services.claude_client import ClaudeClient
from utils.exceptions import IrrelevantRequestError
from services.es_client import ESClient
from utils.formatter import format_execution_result, format_error

logger = logging.getLogger(__name__)


class MessageHandler:
    def __init__(self, claude: ClaudeClient, es: ESClient):
        self._claude = claude
        self._es = es

    def handle(self, text: str, say, thread_ts: str):
        say(text=":hourglass_flowing_sand: 처리 중...", thread_ts=thread_ts)

        try:
            env = self._claude.extract_env(text, thread_ts)
            logger.info(f"env={env}")

            query_result = self._claude.generate_query(text, env, thread_ts)
            logger.info(f"generated index={query_result.index}, query={query_result.query}")
            es_result = self._es.execute_query(query_result.index, query_result.query)
            total = es_result.get("hits", {}).get("total", {}).get("value", 0)
            self._claude.record_result(thread_ts, query_result.index, total)
            msg = format_execution_result(query_result.index, query_result.query, es_result)

            say(text=msg, thread_ts=thread_ts)

        except IrrelevantRequestError:
            say(text="안녕하세요! 저는 Elasticsearch 조회 전용 봇이에요.\n예) `dev 환경에서 티켓 목록 조회해줘`", thread_ts=thread_ts)

        except Exception as e:
            logger.exception("메시지 처리 중 오류 발생")
            say(text=format_error(str(e)), thread_ts=thread_ts)
