# Translation tooling notes

- `references/platform-ps1.md` — EVENT.MPD opcode 44 swaps font pages using TIM indices absent from the EXE. Check event data before declaring alternate sheets unused.
- `references/pipeline.md` — Walking MESS pools independently of their pointer tables recovered 23 complete unreferenced messages. Preserve them until reachability is known.
