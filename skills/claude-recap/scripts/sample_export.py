"""A made-up claude.ai export, for the demo page and the tests. Nothing in here is real.

The sample person writes a lot, mostly late at night, mostly about two subjects, and tends
to hand Claude a job and then keep refining it. Every run with the same arguments gives the
same export.
"""
import datetime as dt
import random
import uuid

SEED = 7
CONVERSATIONS = 190
STREAK_START, STREAK_DAYS = (3, 2), 18
BUSY_DAY, BUSY_EXTRA = (10, 14), 8
LONGEST_TURNS = 41
OTHER_ACTIVE_DAYS = 120
PROJECTS = 4
FEEDBACK = {"up": 12, "down": 3, "total": 15}
TIME_SPENT_FROM_MONTH = 7

# Weight of each hour of the day, midnight first: quiet mornings, busy nights.
HOUR_WEIGHTS = [4, 3, 2, 1, 0, 0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 8, 7, 6, 6, 8, 12, 17, 22, 8]
# (lowest, highest) number of prompts in a conversation, and how often that range comes up.
TURNS = [((1, 1), 20), ((2, 2), 12), ((3, 4), 22), ((5, 9), 28), ((10, 22), 18)]
# What a prompt does, and how often.
MINUTES_PER_TURN = 9  # the most a prompt and its reply can take, for keeping a chat inside a day
MOVES = [("delegate", 55), ("ask", 25), ("retry", 12), ("plain", 8)]
# Kind of tool call, tool name, share of conversations that use it.
TOOLS = [("web_search", .30), ("artifacts", .28), ("repl", .10), ("conversation_search", .06)]
ATTACH_SHARE = .33
EDIT_SHARE = .10
CODE_TOOLS = ["Bash", "Read", "Edit", "Bash", "Grep"]
# How often each topic comes up, quarter by quarter: the leading topic changes over the year.
SEASON_WEIGHTS = [(56, 20, 6, 6, 6, 6), (24, 48, 8, 8, 6, 6), (22, 16, 38, 10, 8, 6), (46, 24, 8, 8, 8, 6)]

TOPICS = {
    "ko": [
        ("글쓰기", ["블로그 글 초안 다듬기", "뉴스레터 도입부 고치기", "에세이 문단 순서 잡기", "소개글 세 가지 버전", "긴 글 요약본 만들기"]),
        ("영어·번역", ["영문 메일 자연스럽게", "발표 대본 번역", "영어 표현 뉘앙스 비교", "자기소개 영작", "계약서 문장 풀이"]),
        ("여행", ["교토 3박 4일 일정", "제주 비 오는 날 코스", "유럽 기차 예약 순서", "가족 여행 짐 목록"]),
        ("요리", ["냉장고 재료로 저녁", "일주일 도시락 계획", "손님상 메뉴 구성"]),
        ("업무 자동화", ["폴더 정리 스크립트", "엑셀 합치기 자동화", "회의록 서식 변환"]),
        ("운동", ["주 3회 달리기 계획", "홈트 루틴 짜기"]),
    ],
    "en": [
        ("Writing", ["Tightening a blog draft", "Newsletter opening rewrite", "Ordering the essay", "Three takes on a bio", "Summary of a long piece"]),
        ("Languages", ["Natural-sounding email", "Translating a talk script", "Nuance between two phrasings", "Self-introduction in French", "Unpacking a contract clause"]),
        ("Travel", ["Four days in Kyoto", "Rainy-day plan for Lisbon", "Booking trains in order", "Family trip packing list"]),
        ("Cooking", ["Dinner from what is in the fridge", "A week of packed lunches", "Menu for six guests"]),
        ("Automation", ["Folder tidy-up script", "Merging spreadsheets", "Reformatting meeting notes"]),
        ("Fitness", ["Three runs a week", "A routine without equipment"]),
    ],
}
CODING_TOPIC = 4  # index of the topic whose conversations are Claude Code sessions
PROMPTS = {
    "ko": {
        "first": "새해 계획을 한 장짜리 표로 정리해줘. 분기마다 목표 세 개씩이면 좋겠어.",
        "delegate": ["이 문단을 절반 길이로 줄여줘.", "제목 후보를 다섯 개 만들어줘.", "지금 내용으로 표를 만들어줘.",
                     "그럼 두 번째 안으로 끝까지 써줘.", "일단 목차부터 잡아줘.", "이거 존댓말로 옮겨줘.", "그냥 한 줄로 요약해줘."],
        "ask": ["이 표현은 어때?", "둘 중에 뭐가 더 자연스러울까?", "왜 이 순서가 더 나은지 알려줘.", "혹시 빠진 내용이 있을까?"],
        "retry": ["아니, 다시 써줘. 너무 딱딱해.", "그거 말고 더 짧게 해줘.", "다시 해줘. 첫 문장은 그대로 두고."],
        "plain": ["오케이 좋아", "고마워", "ㅇㅇ 이대로 갈게"],
    },
    "en": {
        "first": "Turn my plans for the year into a one-page table, with three goals per quarter.",
        "delegate": ["Please rewrite this paragraph at half the length.", "Give me five title options.", "Make a table from what we have.",
                     "Okay, write the second version out in full.", "Just draft the outline first.", "Rewrite this in a warmer tone.", "Summarize it in one line."],
        "ask": ["How does this phrasing sound?", "Which of the two reads more naturally?", "Why is this order better?", "What is missing here?"],
        "retry": ["No, write it again. It reads too stiff.", "Not that one, make it shorter instead.", "Again, but keep the first sentence."],
        "plain": ["Okay, good", "Thanks", "Going with this one"],
    },
}


def _pick(rng, rows):
    """One value from (value, weight) rows."""
    values, weights = zip(*rows)
    return rng.choices(values, weights=weights)[0]


def _new_id(rng):
    return str(uuid.UUID(int=rng.getrandbits(128)))


def _stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%S.%f") + "Z"


def _active_days(rng, year, end):
    """(streak days, other days): the days this person opened Claude, up to end."""
    start = dt.date(year, 1, 1)
    streak = [dt.date(year, *STREAK_START) + dt.timedelta(days=i) for i in range(STREAK_DAYS)]
    streak = [d for d in streak if d <= end]
    span = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    others = rng.sample(span, min(OTHER_ACTIVE_DAYS, len(span)))
    return streak, sorted(set(others) - set(streak))


def _reply(rng, parent, when, coding, tools):
    blocks = [{"type": "text", "text": "..."}]
    for name in tools:
        blocks.append({"type": "tool_use", "name": name})
    if coding:
        for name in rng.sample(CODE_TOOLS, 3):
            blocks.append({"type": "tool_use", "name": name, "integration_name": "Claude Code"})
    return {"uuid": _new_id(rng), "sender": "assistant", "text": "...", "content": blocks,
            "created_at": _stamp(when), "attachments": [], "files": [], "parent_message_uuid": parent}


def _prompt(rng, parent, when, text, attach):
    return {"uuid": _new_id(rng), "sender": "human", "text": text, "content": [{"type": "text", "text": text}],
            "created_at": _stamp(when), "attachments": [{"file_name": "notes.txt"}] if attach else [],
            "files": [], "parent_message_uuid": parent}


def _conversation(rng, lang, day, topic_index, turns, last_minute, first_text=None):
    label, titles = TOPICS[lang][topic_index]
    when = dt.datetime(day.year, day.month, day.day, _pick(rng, list(enumerate(HOUR_WEIGHTS))), rng.randrange(60))
    if first_text:
        when = when.replace(hour=0, minute=0)  # the year's first question has to come first
    # Start early enough that the last reply still lands on or before the final day.
    when = min(when, last_minute - dt.timedelta(minutes=turns * MINUTES_PER_TURN))
    tools = [name for name, share in TOOLS if rng.random() < share]
    attach, texts = rng.random() < ATTACH_SHARE, PROMPTS[lang]
    messages, parent = [], None
    for turn in range(turns):
        move = "delegate" if turn == 0 else _pick(rng, MOVES)
        text = first_text if turn == 0 and first_text else rng.choice(texts[move])
        ask = _prompt(rng, parent, when, text, attach and turn == 0)
        messages.append(ask)
        if turn == 1 and rng.random() < EDIT_SHARE:
            # The same prompt sent a second time from the same point: an edited message.
            messages.append(_prompt(rng, parent, when + dt.timedelta(seconds=40), rng.choice(texts["retry"]), False))
        when += dt.timedelta(minutes=rng.randint(1, 3))
        answer = _reply(rng, ask["uuid"], when, topic_index == CODING_TOPIC, tools if turn == 0 else [])
        messages.append(answer)
        parent = answer["uuid"]
        when += dt.timedelta(minutes=rng.randint(1, 5))
    conv = {"uuid": _new_id(rng), "name": rng.choice(titles), "summary": "",
            "created_at": messages[0]["created_at"], "updated_at": messages[-1]["created_at"],
            "account": {"uuid": "sample"}, "chat_messages": messages}
    return conv, label


def make(lang="ko", year=2026, end=None, seed=SEED):
    """The sample export: conversations, a topic for each, and the optional files' contents."""
    rng = random.Random(seed)
    end = max(min(end or dt.date(year, 12, 31), dt.date(year, 12, 31)), dt.date(year, 1, 1))
    last_minute = dt.datetime(end.year, end.month, end.day, 23, 59)
    streak, others = _active_days(rng, year, end)
    busy = dt.date(year, *BUSY_DAY)
    days = streak + ([busy] * BUSY_EXTRA if busy <= end else [])
    days += [rng.choice(others or streak) for _ in range(CONVERSATIONS - len(days))]
    conversations, assign = [], {}
    for n, day in enumerate(sorted(days)):
        low, high = _pick(rng, TURNS)
        turns = LONGEST_TURNS if n == CONVERSATIONS // 2 else rng.randint(low, high)
        first = PROMPTS[lang]["first"] if n == 0 else None
        topic = _pick(rng, list(enumerate(SEASON_WEIGHTS[(day.month - 1) // 3])))
        conv, label = _conversation(rng, lang, day, topic, turns, last_minute, first)
        conversations.append(conv)
        assign[conv["uuid"]] = label
    spent = {d.isoformat(): rng.randint(600, 5400) for d in sorted(set(days)) if d.month >= TIME_SPENT_FROM_MONTH}
    return {"conversations": conversations, "assign": assign, "projects": PROJECTS,
            "feedback": dict(FEEDBACK), "time_spent": spent, "cloud": {"rows": [], "runs": []}}
