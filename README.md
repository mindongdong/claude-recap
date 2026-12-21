# claude-recap

**Claude와 보낸 한 해를, 13장으로.**

claude.ai 대화 기록으로 한 해를 돌아보는 리캡을 만드는 Claude 스킬입니다. 얼마나, 무엇을, 어떻게 이야기했는지 넘겨 보고, 마지막에 내 한 해를 한 문장으로 받습니다.

**[소개 페이지와 데모 보기 →](https://mindongdong.github.io/claude-recap/)** · [English](README.en.md)

<img src="docs/img/share-ko.png" width="260" alt="공유 이미지 예시: 밤 10시에, 글쓰기 이야기를, 116일 동안 나눈 한 해. 아래에 기록 세 개. 샘플 데이터입니다.">

## 만드는 법

### 1. Claude에서 대화 내보내기

claude.ai 웹이나 데스크톱 앱에서 합니다. 모바일 앱에서는 할 수 없습니다.

**① Settings에서 Privacy를 열고, ② Export data를 누릅니다.**

<img src="docs/img/export-1-privacy.png" width="720" alt="Settings 화면. 왼쪽 메뉴의 Privacy와 Your data 아래의 Export data 버튼에 표시가 있다.">

**① 기간을 고르고, ② Export를 누릅니다.** 올해 리캡이라면 Custom에서 1월 1일부터 오늘까지로 맞춥니다. All을 골라도 됩니다. 리캡은 올해 대화만 셉니다.

<img src="docs/img/export-2-range.png" width="720" alt="Export data 화면. 기간을 고르는 줄과 오른쪽 위의 Export 버튼에 표시가 있다.">

**메일로 온 링크를 누릅니다.** `manifest-….json`이라는 작은 파일이 내려받아집니다. 열어 볼 필요 없이 내려받기 폴더에 그대로 두세요. 링크는 24시간 동안만 쓸 수 있습니다.

### 2. 스킬 설치

Claude Code에 이 문장을 붙여 넣습니다. Python 3.9 이상이 필요하고, 따로 설치할 패키지는 없습니다.

```text
https://github.com/mindongdong/claude-recap 저장소의 skills/claude-recap 폴더를 내 ~/.claude/skills/claude-recap 에 설치해줘
```

### 3. Claude에게 말하기

새 대화에서 이렇게 말합니다.

```text
Claude 리캡 만들어줘
```

Claude가 내보내기 파일을 받아 오고, 리캡을 만들어 브라우저에 엽니다. 파일을 받기 전에 먼저 물어봅니다. 기본 브라우저가 claude.ai에 로그인돼 있어야 합니다.

마지막 카드에서 이미지에 넣을 기록을 고르고, **이미지 저장**으로 공유합니다.

## 무엇이 나오나

- **얼마나**: 첫 질문, 활동 리듬, 자주 찾은 시간
- **무엇을**: 올해의 주제, 분기마다 바뀐 1위 주제, 가장 길었던 대화
- **어떻게**: 대화 깊이, 프롬프트 습관, 깐깐함, 도구
- **올해의 한 문장**: "밤 10시에, 글쓰기 이야기를, 116일 동안 나눈 한 해"처럼 내 기록으로 만든 문장

카드 전체는 [소개 페이지](https://mindongdong.github.io/claude-recap/#cards)에서 볼 수 있습니다.

## 개인정보

- 계산은 모두 내 컴퓨터에서 합니다. Claude가 읽는 것은 주제를 묶기 위한 대화 제목뿐이고, 본문은 스크립트가 세기만 합니다.
- 공유 이미지에는 올해의 한 문장과 직접 고른 기록 세 개만 들어갑니다. 주제는 가릴 수 있습니다.
- 내려받은 zip에는 모든 대화가 들어 있습니다. 다 쓰고 나면 지울지 직접 정하세요.

## 더 보기

- [소개 페이지](https://mindongdong.github.io/claude-recap/): 카드 13장 전체, 넘겨 보는 데모, Claude 앱에서 쓰는 법, 직접 실행하는 법
- [SKILL.md](skills/claude-recap/SKILL.md): 옵션, 숫자를 세는 기준, 막혔을 때
- [CONTRIBUTING.md](CONTRIBUTING.md): 테스트, 언어 추가

Anthropic과 무관한 비공식 프로젝트입니다. [MIT 라이선스](LICENSE)
