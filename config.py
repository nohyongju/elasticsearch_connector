import os
from dotenv import load_dotenv

load_dotenv()

# Slack
SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
SLACK_APP_TOKEN = os.environ["SLACK_APP_TOKEN"]
SLACK_SIGNING_SECRET = os.environ["SLACK_SIGNING_SECRET"]

# Elasticsearch
ES_HOST = os.environ["ES_HOST"]
ES_USER = os.environ.get("ES_USER", "")
ES_PASSWORD = os.environ.get("ES_PASSWORD", "")
ES_VERIFY_CERTS = os.environ.get("ES_VERIFY_CERTS", "true").lower() == "true"

# OpenAI
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o")

# App Settings
DEFAULT_ENV = os.environ.get("DEFAULT_ENV", "dev")
MAX_QUERY_RESULT_SIZE = int(os.environ.get("MAX_QUERY_RESULT_SIZE", "10"))
MAPPING_REFRESH_INTERVAL_HOURS = int(os.environ.get("MAPPING_REFRESH_INTERVAL_HOURS", "6"))

ENVIRONMENTS = ["dev"]

INDEX_NAMES = [
    "api_doc",
    "api_doc_menu",
    "cstalk_active_talk",
    "cstalk_faq",
    "cstalk_grouptalk_related_talk",
    "cstalk_guest_specification",
    "cstalk_knowledge",
    "cstalk_member",
    "cstalk_partner",
    "cstalk_reception_log",
    "cstalk_search_aggregation",
    "cstalk_search_talk",
    "cstalk_task",
    "cstalk_ticket",
    "cstalk_work",
    "insight_active_ticket_event",
    "insight_bizform_request_event",
    "insight_bizform_response_daily_statistic",
    "insight_bizform_response_event",
    "insight_bizform_user_daily_statistic",
    "insight_cannot_reception_event",
    "insight_center_daily_statistic",
    "insight_center_time_statistic",
    "insight_faq_talk_bot_response_event",
    "insight_faq_talk_bot_usage_statistic",
    "insight_faq_talk_daily_statistic",
    "insight_faq_talk_time_statistic",
    "insight_faq_talk_transform",
    "insight_faq_talk_transform_history",
    "insight_faq_view_history",
    "insight_team_daily_statistic",
    "insight_ticket_message_event",
    "insight_ticket_transform",
    "insight_topic_daily_statistic",
    "insight_user_activity_daily_statistic",
    "insight_user_daily_statistic",
    "insight_work_transform",
    "messaging_group_channel",
    "messaging_message",
    "messaging_open_channel",
    "messaging_user",
    "platform-section-document",
    "search_aggregation",
]


def get_index_name(env: str, index: str) -> str:
    return f"cowork-{env}_{index}"


ENV_ALIASES = {
    "개발": "dev",
    "테스트": "test",
    "스톤": "stone",
    "릴리즈": "release",
    "데모": "demo",
}
