"""Keyword rules for the sentence-based numbers, kept apart per language.

These numbers (role, pickiness, habits, fallback topics) are approximations: a rule sees
words, not meaning. The page says so next to each of them. To support a language, add its
entry to every table here; nothing else needs to change.
"""
import re

FLAGS = re.IGNORECASE
RULE_CHARS = 600  # how much of a message the role rules read

# Asking Claude to explain or judge. Checked before DELEGATE so that "알려줘" and
# "explain this" count as asking even though they are phrased as requests.
ASK = {
    "ko": r"[?？]|어때|어떨까|어떻게|왜\b|왜 |뭐야|뭔가|무엇|인가요|일까|맞아|맞나|차이|의견|가능해|가능한가"
          r"|되나|될까|괜찮|좋을까|나을까|어느|뭐가|(알려|설명해|말해|가르쳐|추천해|비교해|평가해|봐)\s?(줘|주세요|줄래|주라)",
    "en": r"\?|\b(why|how|what|which|should i|do you think|thoughts|opinion|recommend|explain|compare"
          r"|is it|are there|can i|would it)\b",
}

# Handing Claude a job to do.
DELEGATE = {
    "ko": r"(줘|주세요|줄래|주라|줘라|해라|해봐|부탁|하자|ㄱㄱ|진행해|진행시켜)",
    "en": r"\b(write|make|create|build|fix|change|add|generate|draft|translate|summari[sz]e|rewrite"
          r"|convert|implement|refactor|update|remove|give me|show me|list)\b",
}

# A follow-up that sends the answer back for another try.
RETRY = {
    "ko": r"다시|아니(?!면)|말고|수정|틀렸|틀린|잘못|다르게|이상해|안\s?돼|안\s?되|고쳐|바꿔|원래대로|되돌려",
    "en": r"\b(again|nope|not what|wrong|instead|redo|retry|revert|undo|doesn'?t work"
          r"|still (not|broken|wrong)|fix (it|this|that)|change (it|this|that))\b|\bno,",
}

# Habit expressions shown as "most used". Label first, pattern second.
EXPRESSIONS = {
    "ko": [
        ("~해줘", r"해\s?줘"), ("~알려줘", r"알려\s?줘"), ("~주세요", r"주세요"), ("혹시", r"혹시"),
        ("근데", r"근데"), ("그럼", r"그럼|그러면"), ("아니", r"아니(?!면)"), ("다시", r"다시"),
        ("왜", r"왜"), ("어떻게", r"어떻게"), ("좀", r"(?<![가-힣])좀(?![가-힣])"), ("그냥", r"그냥"),
        ("일단", r"일단"), ("오케이", r"오케이|ㅇㅋ"), ("ㅇㅇ", r"ㅇㅇ"), ("ㅋㅋ", r"ㅋㅋ"),
        ("ㅠㅠ", r"[ㅠㅜ]{2}"), ("고마워", r"고마워|감사|땡큐"), ("좋아", r"좋아|좋네|굿"), ("진짜", r"진짜"),
        ("약간", r"약간"), ("지금", r"지금"), ("이거", r"이거"), ("어때", r"어때"), ("맞아?", r"맞아|맞나|맞지"),
        ("가능해?", r"가능(해|한가|할까|하나|한지|하니)"), ("쉽게", r"쉽게"), ("자세히", r"자세히|자세하게"), ("간단히", r"간단히|간단하게|짧게"),
        ("예시", r"예시|예를 들"), ("ㄱㄱ", r"ㄱㄱ"), ("제발", r"제발"),
    ],
    "en": [
        ("please", r"\bplease\b|\bpls\b"), ("thanks", r"\bthanks?\b|\bthank you\b|\bty\b"),
        ("can you", r"\bcan you\b"), ("could you", r"\bcould you\b"), ("why", r"\bwhy\b"),
        ("how", r"\bhow\b"), ("just", r"\bjust\b"), ("actually", r"\bactually\b"),
        ("again", r"\bagain\b"), ("okay", r"\bok(ay)?\b"), ("maybe", r"\bmaybe\b"),
        ("quick", r"\bquick(ly)?\b"), ("example", r"\bexamples?\b"), ("simple", r"\bsimpl[ey]\b"),
        ("lol", r"\blol\b|\bhaha"), ("what if", r"\bwhat if\b"), ("I think", r"\bi think\b"),
        ("help", r"\bhelp\b"),
    ],
}

# Fallback topics, used only when no topic file is given. Matched against conversation
# titles in this order; the first hit wins. Each row: key, labels, Korean keywords (matched
# anywhere, since particles attach to them), English keywords (whole words only).
TOPICS = [
    ("coding", {"ko": "코딩", "en": "Coding"},
     r"코드|코딩|개발|버그|에러|오류|서버|배포|함수|스크립트|프론트|백엔드|플러그인|스킬|앱|웹",
     r"api|python|javascript|typescript|react|git|github|sql|debug|code|coding|bug|error|deploy|css|html|mcp|app|docker|linux"),
    ("writing", {"ko": "글쓰기", "en": "Writing"},
     r"작성|문서|이메일|메일|보고서|자소서|자기소개|에세이|블로그|초안|교정|첨삭",
     r"writing|draft|email|essay|report|letter|resume|cover letter"),
    ("career", {"ko": "커리어", "en": "Career"},
     r"면접|이력서|취업|커리어|이직",
     r"interview|career|job"),
    ("work", {"ko": "기획·업무", "en": "Work"},
     r"기획|회의|발표|슬라이드|전략|마케팅|사업|제안서|프로젝트|일정",
     r"ppt|plan|planning|meeting|presentation|strategy|marketing|business|proposal"),
    ("data", {"ko": "데이터", "en": "Data"},
     r"데이터|엑셀|통계|차트|스프레드시트",
     r"data|excel|spreadsheet|chart|statistics"),
    ("language", {"ko": "언어·번역", "en": "Languages"},
     r"번역|영어|일본어|중국어|문법",
     r"translate|translation|english|grammar"),
    ("design", {"ko": "디자인·창작", "en": "Design"},
     r"디자인|로고|이미지|그림|영상|음악|작곡",
     r"ui|ux|creative|design|logo|image|video|music"),
    ("study", {"ko": "공부", "en": "Study"},
     r"설명|개념|공부|학습|시험|과제|강의|수업|숙제|요약|정리",
     r"explain|study|exam|homework|lecture|course"),
    ("research", {"ko": "조사·분석", "en": "Research"},
     r"조사|분석|비교|리서치|검색|뉴스|시장",
     r"research|analysis|compare|comparison|review"),
    ("life", {"ko": "생활", "en": "Everyday"},
     r"추천|여행|요리|레시피|쇼핑|선물|영화|게임|운동",
     r"travel|recipe|recommend|gift|movie|game"),
]
OTHER_TOPIC = {"ko": "기타", "en": "Other"}

# Titles on these subjects are never ranked or named on the page.
SENSITIVE = (r"건강|증상|병원|우울|불안|상담|심리|정신|진단|치료|다이어트|연애|이별|health|symptom|therap"
             r"|depress|anxi|medical|diagnos")


def _any_language(table):
    return re.compile("|".join("(?:%s)" % p for p in table.values()), FLAGS)


ASK_RE = _any_language(ASK)
DELEGATE_RE = _any_language(DELEGATE)
RETRY_RE = _any_language(RETRY)
SENSITIVE_RE = re.compile(SENSITIVE, FLAGS)
EXPRESSION_RES = [(label, re.compile(pattern, FLAGS))
                  for rows in EXPRESSIONS.values() for label, pattern in rows]
TOPIC_RES = [(key, labels, re.compile(r"%s|\b(?:%s)\b" % (ko, en), FLAGS)) for key, labels, ko, en in TOPICS]


def role_of(text):
    """(delegate weight, ask weight) for one message, summing to 1, or zeros when no rule matched.

    A message that does both is split by how often each kind of phrase appears. Only the
    start is read, because long messages are mostly pasted material, not the request.
    """
    head = text[:RULE_CHARS]
    ask = len(ASK_RE.findall(head))
    delegate = len(DELEGATE_RE.findall(ASK_RE.sub(" ", head)))
    total = ask + delegate
    return (delegate / total, ask / total) if total else (0.0, 0.0)


def is_retry(text):
    return bool(RETRY_RE.search(text))


def expressions_in(text):
    return [label for label, pattern in EXPRESSION_RES if pattern.search(text)]


def fallback_topic(title, lang):
    """Topic label for a title, or None when it is sensitive and must stay unnamed."""
    if SENSITIVE_RE.search(title):
        return None
    for _key, labels, pattern in TOPIC_RES:
        if pattern.search(title):
            return labels.get(lang, labels["en"])
    return OTHER_TOPIC.get(lang, OTHER_TOPIC["en"])
