# Working rules for this repo

- This is the workspace for the Bafang M500/M600 firmware patcher. Read
  `docs/knowledge_base.md` before changing the engine, and update it (and its
  changelog) when a finding, test result or decision changes.
- Never flash anything. Every output is UNTESTED; keep the stock file and a way back.
- Use only our own disassembly of the official images and the documents listed in the
  knowledge base. Offset notes from elsewhere (for example "Information after
  Diffing" in the Bafang_M500_M600 repo's `Firmwares/Readme.md`) are untested: note
  them, never rely on them.
- Never commit firmware files (stock, patched or the owner's custom file).
  `tests/fetch_stock.py` downloads the six stock images into the ignored `firmware/`.
- After any engine change: `python3 -I tests/run_all.py` and
  `xvfb-run -a python3 tests/test_gui.py` must pass; with no options the output must
  stay byte-identical to the input on all six builds.
- Every address lives in `bafangpatch.MODELS`; the emulator call sites live in
  `emu/emulators.py`. Keep both in sync with the knowledge base tables.
