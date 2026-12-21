# claude-recap

**Your year with Claude, in 13 cards.**

A Claude skill that turns your claude.ai chat history into a recap of your year: how much you talked, what about, and how. It ends with your year in one sentence.

**[Project page and demo →](https://mindongdong.github.io/claude-recap/)** (in Korean) · [한국어](README.md)

<img src="docs/img/share-en.png" width="260" alt="Sample share image: Around 10 PM, about Writing, across 116 days, with three records below. Made-up data.">

## How to make yours

### 1. Export your chats from Claude

Do this on claude.ai or in the desktop app. The mobile apps can't request an export.

**① Open Privacy in Settings, then ② press Export data.**

<img src="docs/img/export-1-privacy.png" width="720" alt="The Settings screen, with Privacy in the left menu and the Export data button under Your data marked.">

**① Pick the range, then ② press Export.** For this year's recap, choose Custom and set January 1 to today. All works too: the recap only counts this year's chats.

<img src="docs/img/export-2-range.png" width="720" alt="The Export data screen, with the range row and the Export button at the top right marked.">

**Open the link in the email.** It downloads a small file named `manifest-….json`. You don't need to open it; leave it in your downloads folder. The link works for 24 hours.

### 2. Install the skill

Paste this into Claude Code. You need Python 3.9 or newer and no extra packages.

```text
Install the skills/claude-recap folder from https://github.com/mindongdong/claude-recap into my ~/.claude/skills/claude-recap
```

### 3. Ask Claude

In a new chat, say:

```text
Make my Claude recap
```

Claude fetches the export files, builds the recap and opens it in your browser. It asks before downloading anything. Your default browser has to be signed in to claude.ai.

On the last card, pick the records you want on the image and share it with **Save image**.

## What you get

- **How much**: your first question, your rhythm, the hours you came back
- **What about**: your topics of the year, the leading topic of each quarter, your longest chat
- **How**: depth, prompt habits, pickiness, tools
- **Your year in a sentence**: built from your own records, such as "Around 10 PM, about Writing, across 116 days"

Every card is on the [project page](https://mindongdong.github.io/claude-recap/#cards).

## Privacy

- Everything is computed on your machine. Claude reads only your chat titles, to sort them into topics; the scripts count the messages themselves and never print them.
- The share image holds your sentence and up to three records you pick. The topic can be hidden.
- The downloaded zips hold all your conversations. Whether to delete them afterwards is up to you.

## More

- [Project page](https://mindongdong.github.io/claude-recap/) (in Korean): all 13 cards, a demo you can tap through, using it in the Claude app, running it yourself
- [SKILL.md](skills/claude-recap/SKILL.md): options, how each number is counted, troubleshooting
- [CONTRIBUTING.md](CONTRIBUTING.md): tests, adding a language

An unofficial project, not affiliated with Anthropic. [MIT license](LICENSE)
