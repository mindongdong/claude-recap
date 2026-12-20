# claude-recap

**Claude를 어떻게 쓰는지, 네 글자로.**

claude.ai 데이터 내보내기로 한 해를 돌아보는 13장짜리 스토리를 만들고, 마지막에 `TDNF` 같은 네 글자 유형을 알려 주는 Claude 스킬입니다. 개발자가 아니어도, 채팅만 써도 됩니다.

[English](README.en.md)

<p>
  <img src="docs/img/share-ko.png" width="250" alt="공유 이미지 예시: TDNF, 심야의 외길 디렉터. 네 축 슬라이더, 숫자 다섯 개, Top 주제가 있다.">
</p>

<img src="docs/img/board-ko.png" alt="카드 13장 전체: 오프닝, 활동 리듬, 시간대, 주제 레이스, 올해의 대화, 대화 깊이, 역할, 프롬프트 습관, 깐깐함 지수, 도구 활용, 코딩 세션, AI 활용 유형, 요약">

위 화면은 지어낸 샘플 데이터입니다.

- **소개 페이지**: 전체 카드, 튜토리얼, 넘겨 볼 수 있는 데모가 [docs/index.html](docs/index.html)에 있습니다. GitHub Pages를 켜면 `https://mindongdong.github.io/claude-recap/`에서 열립니다.
- **데모만 보기**: [docs/demo-ko.html](docs/demo-ko.html)을 내려받아 브라우저로 엽니다.

Anthropic과 무관한 비공식 프로젝트입니다.

## 네 글자 유형

네 축에서 한쪽씩 골라 코드를 만듭니다. 축마다 근거 숫자를 카드에 함께 보여 줍니다.

| 자리 | 문자 | 뜻 | 기준 |
| --- | --- | --- | --- |
| 1 | `O` / `T` | 원샷 / 티키타카 | 내가 메시지를 세 개 이상 보낸 대화의 비율 |
| 2 | `D` / `P` | 위임 / 사고 파트너 | "만들어줘" 같은 맡기기 대 "어때?" 같은 묻기 |
| 3 | `M` / `N` | 아침형 / 올빼미형 | 아침(5~12시) 대 밤(21~5시) 메시지 |
| 4 | `F` / `W` | 한 우물 / 멀티 | 상위 두 주제가 차지하는 비율 |

- 기준은 50%입니다. 45~55%로 나오면 어느 쪽도 아닌 것으로 보고 `X`를 씁니다.
- 이름은 `시간 + 폭 + 명사`로 붙습니다. 예: `TDNF`는 "심야의 외길 디렉터".

| 깊이 \ 역할 | 위임 `D` | 사고 파트너 `P` | 반반 `X` |
| --- | --- | --- | --- |
| 원샷 `O` | 스나이퍼 | 질문 수집가 | 해결사 |
| 티키타카 `T` | 디렉터 | 토론가 | 협업가 |
| 반반 `X` | 매니저 | 탐구자 | 균형파 |

재미로 보는 분류입니다. 역할 축은 키워드 규칙으로 센 근사치이고, 카드에도 그렇게 적혀 있습니다.

## 먼저 구경하기

내보내기 없이 샘플로 바로 볼 수 있습니다. Python 3.9 이상만 있으면 되고, 설치할 패키지는 없습니다.

```bash
python3 skills/claude-recap/scripts/recap.py demo
```

`recap-demo.html`이 만들어집니다.

## 내 리캡 만들기

### 1. 내보내기 요청

claude.ai 웹이나 데스크톱 앱에서 Settings → Privacy → Export data를 누릅니다. 몇 분 뒤 메일이 옵니다. 모바일 앱에서는 요청할 수 없습니다.

### 2. Claude Code에서

설치되는 것은 이 저장소의 `skills/claude-recap` 폴더 하나입니다.

가장 쉬운 방법은 Claude Code에 이 문장을 붙여 넣는 것입니다.

```text
https://github.com/mindongdong/claude-recap 저장소의 skills/claude-recap 폴더를 내 ~/.claude/skills/claude-recap 에 설치해줘
```

직접 하려면 저장소를 받은 뒤 그 폴더만 복사합니다.

```bash
git clone https://github.com/mindongdong/claude-recap ~/claude-recap
```

```bash
mkdir -p ~/.claude/skills && cp -R ~/claude-recap/skills/claude-recap ~/.claude/skills/
```

설치한 뒤 새 대화에서 이렇게 말합니다.

```text
Claude 리캡 만들어줘
```

Claude가 내보내기 파일을 받아 오고, 대화 제목을 주제로 묶고, 페이지를 만들어 엽니다. 파일을 내려받기 전에 먼저 물어봅니다.

### 3. Claude 앱(채팅)에서

`skills/claude-recap` 폴더를 ZIP으로 묶어 Settings → Capabilities → Skills에 올린 뒤, 대화에 `conversations-000.zip`을 첨부하고 리캡을 요청합니다. 이 경로는 같은 스크립트를 쓰지만 실제 채팅 환경에서는 아직 시험하지 못했습니다.

```bash
cd ~/claude-recap/skills && zip -r claude-recap-skill.zip claude-recap -x "*/__pycache__/*"
```

### Claude 없이 직접 돌리기

```bash
python3 skills/claude-recap/scripts/recap.py build --input ~/Downloads/conversations-000.zip --lang ko
```

이 경우 주제는 키워드 규칙으로 묶여서 Claude가 묶을 때보다 거칩니다. 전체 옵션은 [SKILL.md](skills/claude-recap/SKILL.md)에 있습니다.

## 카드 13장

오프닝(올해 첫 질문) → 활동 리듬 → 시간대 → 주제 레이스 → 올해의 대화 → 대화 깊이 → 역할 → 프롬프트 습관 → 깐깐함 지수 → 도구 활용 → 코딩 세션 → AI 활용 유형 → 요약.

마지막 카드의 "이미지 저장"을 누르면 1080×1920 공유 이미지가 저장됩니다. 한국어와 영어를 지원합니다(`--lang en`).

## 개인정보

- 모든 계산은 내 컴퓨터에서 합니다. 페이지는 열 때 웹폰트(Pretendard)를 jsDelivr에서 받아 옵니다. 버전과 해시를 고정해 두었고, 이 요청 말고는 아무것도 주고받지 않습니다.
- 스크립트는 대화 본문의 글자 수와 표현만 세고, 본문을 출력하지 않습니다.
- Claude가 읽는 것은 주제를 묶기 위한 대화 제목뿐입니다. 건강이나 인간관계 같은 민감한 주제는 이름 없이 숫자에만 들어갑니다.
- 페이지에 실제 문장이 나오는 곳은 첫 질문과 대화 제목 두 개입니다. `--hide-text`로 뺄 수 있습니다.
- 공유 이미지에는 유형, 숫자 다섯 개, Top 주제만 들어갑니다. Top 주제는 버튼으로 가릴 수 있습니다.
- 내려받은 zip에는 모든 대화가 평문으로 들어 있습니다. 다 쓰고 나면 지울지 직접 정하세요.

## 저장소 구성

| 경로 | 내용 |
| --- | --- |
| `skills/claude-recap/` | 스킬. `SKILL.md`, `scripts/`, `assets/template.html` |
| `docs/` | 소개 페이지, 샘플 데모, 이미지 |
| `tests/` | 샘플 데이터로 도는 테스트 |
| `tools/build_docs.py` | `docs/`의 데모와 이미지를 다시 만드는 스크립트 |

## 개발

```bash
python3 -m unittest discover -s tests
```

```bash
python3 tools/build_docs.py
```

두 번째 명령은 샘플 데이터로 `docs/`의 데모, 카드 이미지, 전체 보기 이미지를 다시 만듭니다. Chrome이 필요합니다.

## 라이선스

[MIT](LICENSE)
