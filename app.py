import logging
import threading

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

import config
from handlers.message_handler import MessageHandler
from services.claude_client import ClaudeClient
from services.es_client import ESClient
from services.mapping_cache import MappingCache

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# 의존성 초기화
es_client = ESClient()
mapping_cache = MappingCache(es_client)
claude_client = ClaudeClient(mapping_cache)
message_handler = MessageHandler(claude_client, es_client)

# Slack 앱 초기화
app = App(token=config.SLACK_BOT_TOKEN, signing_secret=config.SLACK_SIGNING_SECRET)


@app.event("app_mention")
def handle_app_mention(body, say):
    event = body["event"]
    text = event.get("text", "")
    # 봇 멘션 제거 (<@BOTID> 부분)
    import re
    text = re.sub(r"<@\w+>", "", text).strip()

    thread_ts = event.get("thread_ts") or event["ts"]
    message_handler.handle(text, say, thread_ts)


@app.event("message")
def handle_dm(body, say):
    event = body["event"]
    # DM 채널에서 온 메시지만 처리 (채널 타입 im = DM)
    if event.get("channel_type") != "im":
        return
    if event.get("bot_id"):
        return

    text = event.get("text", "").strip()
    thread_ts = event.get("thread_ts") or event["ts"]
    message_handler.handle(text, say, thread_ts)


if __name__ == "__main__":
    if not es_client.ping():
        logger.warning("Elasticsearch 연결 실패 - 매핑 없이 시작합니다")
    else:
        # 백그라운드에서 매핑 로드
        threading.Thread(target=mapping_cache.load_all_environments, daemon=True).start()

    logger.info("Slack 봇 시작 중...")
    SocketModeHandler(app, config.SLACK_APP_TOKEN).start()
