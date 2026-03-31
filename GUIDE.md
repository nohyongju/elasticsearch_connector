# Elasticsearch Query Bot - Guide

자연어로 Elasticsearch 쿼리를 생성하거나 실행해주는 Slack 봇입니다.
OpenAI GPT를 활용해 사용자의 자연어 요청을 ES DSL 쿼리로 변환합니다.

---

## 동작 방식

```
사용자 메시지
    │
    ├─ "쿼리 작성해줘" → OpenAI가 ES 쿼리 생성 → Slack에 쿼리 출력
    └─ "조회해줘 / 실행해줘" → OpenAI가 ES 쿼리 생성 → ES 실행 → 결과 출력
```

- 인덱스 패턴: `cowork-{env}_{index_name}` (예: `cowork-demo_cstalk_ticket`)
- 지원 환경: `dev`, `test`, `stone`, `release`, `demo`
- 앱 시작 시 ES 매핑을 자동으로 읽어와 OpenAI 컨텍스트로 활용

---

## 프로젝트 구조

```
elasticsearch_connector/
├── app.py                        # Slack Bolt 앱 진입점
├── config.py                     # 환경변수 및 인덱스 목록 상수
├── requirements.txt
├── .env.example
│
├── handlers/
│   └── message_handler.py        # 메시지 처리 오케스트레이션
│
├── services/
│   ├── es_client.py              # Elasticsearch 연결 및 쿼리 실행
│   ├── mapping_cache.py          # ES 매핑 캐시 관리
│   └── claude_client.py          # OpenAI API 호출 (인텐트 분류 + 쿼리 생성)
│
├── prompts/
│   └── system_prompt.py          # OpenAI 시스템 프롬프트 템플릿
│
└── utils/
    ├── intent.py                 # 키워드 기반 인텐트 분류
    └── formatter.py              # Slack 메시지 포맷팅
```

---

## 설치 및 실행

### 1. 패키지 설치

```bash
pip install -r requirements.txt
```

### 2. 환경변수 설정

```bash
cp .env.example .env
```

`.env` 파일을 열어 아래 값들을 채웁니다.

```env
# Slack
SLACK_BOT_TOKEN=xoxb-...         # Bot Token (OAuth & Permissions)
SLACK_APP_TOKEN=xapp-...         # App-Level Token (Socket Mode)
SLACK_SIGNING_SECRET=...         # Basic Information > App Credentials

# Elasticsearch
ES_HOST=https://your-es-host:9200
ES_USER=elastic
ES_PASSWORD=your-password
ES_VERIFY_CERTS=true

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o              # 기본값: gpt-4o

# App Settings
DEFAULT_ENV=demo                 # 환경 미지정 시 기본값
MAX_QUERY_RESULT_SIZE=10         # 실행 시 최대 결과 건수 (최대 100)
```

### 3. 실행

```bash
python app.py
```

---

## Slack 앱 설정

### 1. 앱 생성

[api.slack.com/apps](https://api.slack.com/apps) → **Create New App** → **From scratch**

### 2. Socket Mode 활성화

**Socket Mode** 메뉴 → **Enable Socket Mode** 켜기
**App-Level Token** 생성 → Scope: `connections:write` → 토큰 복사 (`xapp-...`)

### 3. Bot Token Scopes 설정

**OAuth & Permissions** → **Bot Token Scopes** → 아래 추가:

| Scope | 용도 |
|-------|------|
| `app_mentions:read` | 채널에서 @봇 멘션 감지 |
| `chat:write` | 메시지 전송 |
| `im:history` | DM 메시지 읽기 |
| `im:read` | DM 채널 정보 읽기 |
| `im:write` | DM 채널 열기 |

### 4. 이벤트 구독 설정

**Event Subscriptions** → **Enable Events** 켜기
**Subscribe to bot events** → 아래 추가:
- `app_mention`
- `message.im`

### 5. 워크스페이스 설치

**OAuth & Permissions** → **Install to Workspace** → Bot Token 복사 (`xoxb-...`)

---

## 사용 방법

### 채널에서 사용 (멘션)

봇을 채널에 초대 후 @멘션으로 사용합니다.

```
@봇이름 demo 환경에서 오픈된 티켓 쿼리 작성해줘
@봇이름 test 환경에서 어제 생성된 티켓 조회해줘
@봇이름 dev에서 최근 1시간 내 메시지 건수 집계해줘
```

### DM으로 사용

봇에게 직접 DM으로 메시지를 보냅니다.

```
demo 환경에서 멤버 수 조회해줘
stone에서 티켓 상태별 개수 쿼리 만들어줘
```

---

## 사용 예시

### 쿼리만 생성

```
demo 환경에서 오픈 상태 티켓 쿼리 작성해줘
```

**응답:**
```
대상 인덱스: cowork-demo_cstalk_ticket
생성된 쿼리:
{
  "query": {
    "term": {
      "status": "open"
    }
  }
}
```

### 쿼리 생성 + 실행

```
test 환경에서 최근 7일간 생성된 티켓 수 조회해줘
```

**응답:**
```
대상 인덱스: cowork-test_cstalk_ticket
실행 쿼리:
{
  "query": {
    "range": {
      "created_at": { "gte": "now-7d/d" }
    }
  }
}
결과: 총 42건 (23ms)
--- 상위 5건 ---
1. id=T001 | status=open | title=로그인 오류
2. id=T002 | status=closed | title=화면 깨짐
...
```

### 집계 쿼리

```
demo에서 팀별 티켓 수 집계해줘
```

**응답:**
```
대상 인덱스: cowork-demo_cstalk_ticket
집계 결과:
{
  "by_team": {
    "buckets": [
      { "key": "team-A", "doc_count": 120 },
      { "key": "team-B", "doc_count": 87 },
      ...
    ]
  }
}
```

---

## 환경 키워드

메시지 안에 아래 키워드를 포함하면 자동으로 환경이 인식됩니다.

| 키워드 | 환경 |
|--------|------|
| `dev`, `개발` | dev |
| `test`, `테스트` | test |
| `stone`, `스톤` | stone |
| `release`, `릴리즈` | release |
| `demo`, `데모` | demo |

환경 언급이 없으면 기본값(`DEFAULT_ENV`, 기본: `demo`)을 사용합니다.

---

## 지원 인덱스 목록

`cowork-{env}_` 접두사가 붙은 아래 인덱스들을 지원합니다.

| 카테고리 | 인덱스 |
|----------|--------|
| API | `api_doc`, `api_doc_menu` |
| CS Talk | `cstalk_active_talk`, `cstalk_faq`, `cstalk_grouptalk_related_talk`, `cstalk_guest_specification`, `cstalk_knowledge`, `cstalk_member`, `cstalk_partner`, `cstalk_reception_log`, `cstalk_search_aggregation`, `cstalk_search_talk`, `cstalk_task`, `cstalk_ticket`, `cstalk_work` |
| Insight | `insight_active_ticket_event`, `insight_bizform_*`, `insight_cannot_reception_event`, `insight_center_*`, `insight_faq_talk_*`, `insight_team_daily_statistic`, `insight_ticket_*`, `insight_topic_daily_statistic`, `insight_user_*`, `insight_work_transform` |
| Messaging | `messaging_group_channel`, `messaging_message`, `messaging_open_channel`, `messaging_user` |
| 기타 | `platform-section-document`, `search_aggregation` |
