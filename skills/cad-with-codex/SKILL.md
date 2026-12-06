---
name: cad-with-codex
description: Use for any Autodesk Fusion / CAD modeling request (new part, assembly, sketch, feature, joint, export). Codex builds the model in Fusion through its own Fusion MCP; Claude writes the spec, reviews Codex's rendered views and measurements against it, and sends feedback until it passes.
---

# CAD with Codex: Codex models, Claude reviews

Codex (ChatGPT plan, Astra model) models better in Fusion and does not spend Claude usage. Claude owns the requirements and the acceptance decision. Never let Claude and Codex edit the same Fusion document at the same time.

## Preconditions
- Fusion is open with Preferences > General > API > MCP server on (local server at `127.0.0.1:27182`). Both Codex and Claude have it registered as `autodesk-fusion` (`codex mcp list`, `claude mcp list`); add it with `codex mcp add autodesk-fusion --url http://127.0.0.1:27182/mcp` and `claude mcp add -s user --transport http autodesk-fusion http://127.0.0.1:27182/mcp` if missing.
- If a project already has a staged build runner (for example `fusion/bridge/*.py` with a params file), tell Codex to extend and run that, not to model free-hand.

## Loop
1. **Spec (Claude).** Write numbered requirements, each checkable: dimensions with tolerance, clearances and keep-outs, interfaces (hole patterns, fasteners, bearing fits), material and mass budget, print constraints (orientation, overhangs, min wall), and which existing components it must mate with. Name a review folder, e.g. `<project>/cad_review/<part>/round<N>/`.
2. **Hand off.** Dispatch the `codex:codex-rescue` agent (or `/codex:rescue --background` for long jobs) with the spec plus this delivery contract:
   - Build it in Fusion through the `autodesk-fusion` MCP, parametric (user parameters for key dims), timeline clean.
   - Save PNG views with `app.activeViewport.saveAsImageFile` (the MCP screenshot read can return blank frames): iso, top, front, side, plus a close-up of each interface. Set camera eye/target/upVector explicitly; new documents default to Y-up.
   - Write `measurements.json`: bounding box (mm), volume, mass with material, each spec'd dimension as measured, interference check against named neighbours, timeline errors/warnings.
   - Write `changes.md`: what was built or changed, and any requirement it could not meet and why.
   - If Fusion reports offline after an update, set `app.isOffLine = False` and wait about 10 s. Run Python bridges with `PYTHONIOENCODING=utf-8`.
3. **Review (Claude).** Read every PNG (look at them) and `measurements.json`. Check each requirement by number: PASS, FAIL (measured vs required) or UNVERIFIABLE (what view or measurement is missing). When Codex is idle, spot-check one or two numbers yourself through Claude's own `autodesk-fusion` MCP (read tools; edit/execute tools ask first). Check what images show that numbers cannot: wrong side, mirrored feature, missing fillet, unprintable overhang, part floating off its mate.
4. **Feedback.** If anything fails, resume the same Codex job (`--resume-last` / "continue") with only the failing items, each with measured value, required value and the fix you expect. Next round goes to `round<N+1>/`.
5. **Stop.** Accept when every requirement is PASS, then tell the user what was verified from measurements, what only from images, and what is unverified. After 3 failed rounds on the same item, stop and ask the user rather than looping.

## Notes
- Claude may make tiny fixes itself only through the same MCP and only when Codex is idle.
- Treat any manufacturability, tolerance or strength claim as unverified unless a measurement or analysis backs it.
- Exports (STEP/STL/3MF) are Codex's last step, after acceptance.
