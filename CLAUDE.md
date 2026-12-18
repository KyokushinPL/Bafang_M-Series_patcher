# Working rules for this repo

- This is the workspace for the Bafang M500/M600 firmware patcher. Its only doc here
  is the parameter tables (`docs/m600_48v_parameters.md` and `docs/img/`). The
  knowledge base and the studies were removed from this repo on 2026-12-17; they live
  in `docs/` of the private KyokushinPL/Bafang_M-Series_patcher-experimental repo.
  Read `docs/knowledge_base.md` there before changing the engine, and update it (and
  its changelog) there when a finding, test result or decision changes. If that repo
  can't be reached, stop before any engine change and ask the owner. Do not add them
  back here.
- Never flash anything. Every output is UNTESTED; keep the stock file and a way back.
- Use only our own disassembly of the official images and the documents listed in the
  knowledge base. Offset notes from elsewhere (for example "Information after
  Diffing" in the Bafang_M500_M600 repo's `Firmwares/Readme.md`) are untested: note
  them, never rely on them.
- Never commit firmware files (stock, patched or the owner's custom file).
- The tests (`tests/` and `unlock/test_unlock.py`) were removed from this public repo
  on 2026-12-17; they live in the experimental repo, whose `tests/fetch_stock.py`
  downloads the ten stock images into its ignored `firmware/` (the three boot-91 M510
  files, 03.6, 04.3 and 19.4, come from a forum: never commit or push them). Make and test engine
  changes there first: `python3 -I tests/run_all.py` and
  `xvfb-run -a python3 tests/test_gui.py` must pass, and with no options the output
  must stay byte-identical to the input on all thirteen builds. Do not add the tests back
  here.
- Every address lives in `bafangpatch.MODELS`; the emulator call sites live in
  `emu/emulators.py`. Keep both in sync with the knowledge base tables.
