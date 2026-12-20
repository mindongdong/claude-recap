# claude-recap

**How you use Claude, in four letters.**

A Claude skill that turns your claude.ai data export into a 13-card story of your year and ends with a four-letter type such as `TDNF`. It works for anyone who chats with Claude, not only developers.

[한국어](README.md)

<p>
  <img src="docs/img/share-en.png" width="250" alt="Sample share image: TDNF, late-night single-track director, with four sliders, five numbers and the top topic.">
</p>

<img src="docs/img/board-en.png" alt="All 13 cards: opening, rhythm, time of day, topic race, chats of the year, depth, role, prompt habits, pickiness, tools, coding sessions, AI style, summary">

These screens use made-up sample data.

- **Project page**: every card, a tutorial and a demo you can tap through are in [docs/index.html](docs/index.html) (in Korean). With GitHub Pages on, it opens at `https://mindongdong.github.io/claude-recap/`.
- **Demo only**: download [docs/demo-en.html](docs/demo-en.html) and open it in a browser.

An unofficial project, not affiliated with Anthropic.

## The four letters

Each letter is one side of an axis. The card shows the number behind every letter.

| Place | Letter | Meaning | Based on |
| --- | --- | --- | --- |
| 1 | `O` / `T` | One-shot / Back-and-forth | Share of chats where you sent three or more messages |
| 2 | `D` / `P` | Delegate / Thinking partner | Handing off ("write this") against asking ("why?") |
| 3 | `M` / `N` | Morning / Night owl | Morning (5 to 12) against night (21 to 5) messages |
| 4 | `F` / `W` | Focused / Wide | Share of your top two topics |

- The line is at 50%. An axis that lands between 45% and 55% counts as neither and is written `X`.
- The name is `time + breadth + noun`. For example, `TDNF` is "Late-night single-track director".

| Depth \ Role | Delegate `D` | Thinking partner `P` | Even `X` |
| --- | --- | --- | --- |
| One-shot `O` | sniper | question collector | fixer |
| Back-and-forth `T` | director | sparring partner | collaborator |
| Even `X` | manager | explorer | balancer |

It is for fun. The role axis is an estimate from keyword rules, and the card says so.

## Look first

You can see a sample without an export. It needs Python 3.9 or newer and no packages.

```bash
python3 skills/claude-recap/scripts/recap.py demo --lang en
```

This writes `recap-demo.html`.

## Make your own

### 1. Request the export

On claude.ai or the desktop app, go to Settings → Privacy → Export data. The email arrives in a few minutes. The mobile apps can't request one.

### 2. In Claude Code

Only the `skills/claude-recap` folder of this repository gets installed.

The easiest way is to paste this into Claude Code:

```text
Install the skills/claude-recap folder from https://github.com/mindongdong/claude-recap into my ~/.claude/skills/claude-recap
```

To do it yourself, clone the repository and copy that one folder.

```bash
git clone https://github.com/mindongdong/claude-recap ~/claude-recap
```

```bash
mkdir -p ~/.claude/skills && cp -R ~/claude-recap/skills/claude-recap ~/.claude/skills/
```

Then say this in a new chat:

```text
Make my Claude recap
```

Claude fetches the export files, sorts your chat titles into topics, builds the page and opens it. It asks before downloading anything.

### 3. In the Claude app

Zip the `skills/claude-recap` folder, upload it under Settings → Capabilities → Skills, attach `conversations-000.zip` to a chat and ask for your recap. This path runs the same scripts but has not been tested in a real chat yet.

```bash
cd ~/claude-recap/skills && zip -r claude-recap-skill.zip claude-recap -x "*/__pycache__/*"
```

### Without Claude

```bash
python3 skills/claude-recap/scripts/recap.py build --input ~/Downloads/conversations-000.zip --lang en
```

Topics are then sorted by keyword rules, which is rougher than Claude's sorting. All options are in [SKILL.md](skills/claude-recap/SKILL.md).

## The 13 cards

Opening (your first question of the year) → rhythm → time of day → topic race → chats of the year → depth → role → prompt habits → pickiness → tools → coding sessions → AI style → summary.

"Save image" on the last card saves a 1080×1920 share image. Korean and English are supported.

## Privacy

- Everything is computed on your machine. When opened, the page loads a web font (Pretendard) from jsDelivr, pinned to a version and a hash. It makes no other request.
- The scripts count characters and phrases in your messages and never print the text.
- Claude reads only your chat titles, to sort them into topics. Sensitive subjects such as health or relationships are counted but never named.
- Real words appear in two places on the page: your first question and two chat titles. `--hide-text` removes them.
- The share image holds the type, five numbers and your top topic. The topic can be hidden with a button.
- The downloaded zips hold all your conversations in plain text. Whether to delete them afterwards is up to you.

## Layout

| Path | Holds |
| --- | --- |
| `skills/claude-recap/` | The skill: `SKILL.md`, `scripts/`, `assets/template.html` |
| `docs/` | Project page, sample demos, pictures |
| `tests/` | Tests that run on the sample data |
| `tools/build_docs.py` | Rebuilds the demos and pictures in `docs/` |

## Development

```bash
python3 -m unittest discover -s tests
```

```bash
python3 tools/build_docs.py
```

The second command rebuilds the demo pages, card pictures and the all-cards sheet in `docs/` from the sample data. It needs Chrome.

## License

[MIT](LICENSE)
