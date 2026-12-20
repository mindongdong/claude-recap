---
name: claude-recap
description: Build a year recap of how the user used Claude, from their claude.ai data export, as one swipeable HTML page of story cards that ends in a four-letter AI style type (like TDNF) with a shareable image. The cards cover the first question, activity heatmap and streak, topic race, longest chat, depth, role, prompt habits, pickiness, tools and coding sessions. Use this whenever the user asks for a Claude recap, wrapped, year in review, 리캡, 연말 결산, 올해 Claude 얼마나 썼는지, or their Claude type or four-letter code, statistics about their own Claude conversations, and whenever they attach or point to a claude.ai export (a conversations zip, an export manifest JSON), even if they never say the word "recap".
---

# Claude recap

Turn a claude.ai data export into a recap page the user can tap through and share. The
page builds up to a four-letter type, which is what people compare and post. The
scripts do all the counting, so the numbers are exact and repeatable. Your part is to get
the export in, sort the conversation titles into topics, run the build, open the page, and
say what stands out.

The scripts use only the Python standard library (3.9+). Paths below are relative to this
skill's folder.

## Step 1: get the export

The recap needs the `conversations` file of the export. The other files add cards and are
optional: `projects`, `feedback`, `reflections`, `claude_code_cloud`.

**In Claude Code (files on the user's machine).** The export email links to a manifest
JSON, usually already in the downloads folder. Run:

```bash
python3 <skill-dir>/scripts/fetch_export.py
```

It finds the newest manifest, opens each link in the default browser, waits for the zips
to land in the downloads folder, and prints an `inputs:` line to paste into the next
steps. Files that are already there are reused. Pass `--manifest FILE` or
`--downloads DIR` when they are somewhere else. This downloads files to the user's
machine, so tell them what it will fetch and get their go-ahead before the first run.

**In a chat (no access to the user's machine).** Ask the user to attach
`conversations-000.zip` from the export. One file is enough; do not ask for the others
unless they want the coding or projects cards. Use the attached path as `--input`.

If the user has no export yet: Settings > Privacy > Export data, on the web or desktop
app (not the mobile app). The email arrives in a few minutes. While they wait, or when
they only want to see what it looks like, build the page from made-up data:

```bash
python3 <skill-dir>/scripts/recap.py demo --lang ko
```

The demo page is marked as sample data on its first and last card.

## Step 2: sort the titles into topics

```bash
python3 <skill-dir>/scripts/recap.py titles --input <conversations zip> --out titles.json
```

Read `titles.json` (a list of `{"id", "title"}`) and write `topics.json`, an object that
maps each topic label to the ids that belong to it:

```json
{"코딩": ["406bc471", "46ba83e2"], "글쓰기": ["14ad914e"], "-": ["d785c630"]}
```

- Make 6 to 12 labels that fit this user, in the page's language, each short enough for a
  bar chart (about 8 characters in Korean, 2 words in English). Labels drawn from what
  the user actually talked about read better than generic ones.
- Put titles about health, mental state, relationships, finances in trouble, or anything
  the user would not want named on a shared card under `"-"`. Those conversations still
  count in every total; they are just never named or ranked. This matches how Claude's
  own monthly recap treats sensitive topics.
- Leave out ids you cannot place. Do not invent a catch-all label.
- With thousands of titles, read the file in parts and keep one label set throughout.

Give `titles` the same `--year`, `--all` and `--tz` you will give `build`. `titles.json`
holds every conversation title, so write it next to the export, not somewhere shared.

The titles are the only conversation content you read. Skipping this step still works:
without `--topics` the script sorts titles by keyword rules, which is rougher.

## Step 3: build and open

```bash
python3 <skill-dir>/scripts/recap.py build --input <conversations zip> --input <other zips...> \
  --topics topics.json --lang ko
```

Pass every file from step 1 as its own `--input` (zips or extracted folders). Use
`--lang en` when the user writes in English. The default year is the current one (the
previous one during January); `--year N` or `--all` change it.

Then open the HTML for the user (`open` on macOS, `xdg-open` on Linux, `start` on
Windows), or present the file in a chat. Reply briefly: where the file is, two or three
highlights from what the script printed, and which optional files were missing if that
removed a card. The page speaks for itself, so don't recite every card, and leave the
four-letter type for the page to reveal. The last card has a button that saves a
1080x1920 image of the type for sharing.

Tell the user where the downloaded zips are and that they hold all their conversations
in plain text, and that `titles.json` and `topics.json` hold their conversation titles.
Whether to delete them is their call. The page itself loads one web font from jsDelivr
when opened, pinned to a version and a hash, and makes no other request.

## Options

| Option | Use |
| --- | --- |
| `--input PATH` | Export zip or extracted folder; repeat for each file |
| `--topics FILE` | Topic file from step 2 |
| `--lang ko\|en` | Language of the page |
| `--year N`, `--all` | Which year to cover |
| `--tz ZONE` | IANA time zone for days and hours. Default is the machine's zone. In a chat sandbox the machine is not the user's, so pass their zone (ask if unsure; `Asia/Seoul` for a user in Korea) |
| `--hide-text` | Leave out the first question and the two conversation titles |
| `--out FILE` | Output path; default `recap-<year>.html` |
| `--json FILE` | Also write the page's data, for checking a number |

## Keep the conversations private

The export holds everything the user ever wrote to Claude. The scripts read it so that
you don't have to: never open `conversations.json` yourself, print its messages, or
quote them into the conversation to "enrich" the recap. The page carries numbers and
short labels only, with three exceptions that exist for the user's own viewing: the
first question of the year (cut to 90 characters) and the titles of the longest and the
latest-night conversation. `--hide-text` removes them. The summary card and the saved
image never show them. They hold the type, five numbers and the top topic's name, and the
topic can be hidden with the button on the card before saving.

## How the numbers are defined

Give these when the user asks what a number means or doubts it.

- A message is something the user sent: typed text, or an upload with no text. Tool
  results and context that Claude's apps add on their own are not counted.
- A conversation counts when it has at least one message in the year. Days and hours are
  in the user's time zone.
- Depth counts the user's messages per conversation; three or more is "back and forth".
- Role, pickiness and most-used phrases come from keyword rules in `scripts/rules.py`,
  so they are estimates and the cards say so. Role reads the first 600 characters of a
  message and splits it between "hand off" (만들어줘, write, fix) and "ask" (?, 어때, why).
  Pickiness is the share of follow-up messages with a retry phrase (다시, 아니, 말고,
  again, instead).
- "Messages edited" counts places where the user rewrote an earlier message and the
  conversation branched.
- Tools show the share of conversations where each kind was used at least once.
- Coding sessions are conversations in which Claude Code tools ran, plus cloud sessions
  when `claude_code_cloud` is given.
- Time in the app comes from the `reflections` file and only covers days it recorded.
- The AI style has four sliders: depth (share of back-and-forth conversations), role
  (share of asking), time (night 21:00 to 04:59 against morning 05:00 to 11:59), breadth
  (one minus the share of the top two topics). Each side is picked at the halfway point,
  but a slider that shows 45% to 55% counts as even: it adds no word to the type name and
  is written as X in the four-letter code.
  It is for fun, and the card shows the number behind each slider.

## When something goes wrong

- `the export links expired`: links last 24 hours. The user requests a new export.
- `NOT RECEIVED` after the browser opened: the default browser is not logged in to
  claude.ai with that account, or the link was already used. Have the user log in and
  rerun, or click the link in the export email themselves and give you the file path.
  Do not try to download the links from the terminal; they answer only to the logged-in
  browser.
- Several `conversations-00N.zip` parts: pass them all as `--input`; repeats are merged.
- `no conversations found`: the year has no messages. Try `--year` or `--all`.
- Team and Enterprise accounts may not be allowed to export; that is set by their admin.
