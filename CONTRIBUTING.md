# Contributing

Thanks for helping. This project has one hard rule and a few conventions.

## The hard rule: no real conversations

Never commit, attach or paste a real Claude export, a `titles.json`, a `topics.json` or a
recap built from your own data. Everything in this repository (tests, demo pages, pictures)
comes from the made-up export in `skills/claude-recap/scripts/sample_export.py`. If a bug
needs data to show up, add a case to the sample export instead.

## Run the tests

```bash
python3 -m unittest discover -s tests
```

They need Python 3.9 or newer and no packages.

## Change how a card looks

The page is one file: `skills/claude-recap/assets/template.html`. After changing it, rebuild
the demo pages and pictures and look at them:

```bash
python3 tools/build_docs.py
```

This needs Chrome or Chromium. Check `docs/img/board-ko.png` and `docs/img/board-en.png`:
every card has to fit a 390x844 and a 375x667 screen in both languages.

## Add a language

1. `skills/claude-recap/scripts/rules.py`: add the language to `ASK`, `DELEGATE`, `RETRY` and
   `EXPRESSIONS`, and its keywords and labels to `TOPICS`.
2. `skills/claude-recap/assets/template.html`: add a string table next to `KO` and `EN`.
3. `skills/claude-recap/scripts/recap.py`: add the code to the `--lang` choices.
4. `skills/claude-recap/scripts/sample_export.py`: add sample topics and prompts, so the demo
   and the tests cover it.

## Keep the numbers honest

- A number that comes from keyword rules is an estimate, and its card says so.
- The scripts count text and never print it.
- New code stays on the Python standard library.
