# Claude Code setup

My working setup for [Claude Code](https://claude.com/claude-code) as a robotics and engineering student: global rules, a second-opinion agent, a hardware safety gate, a usage-aware status line, a Codex hand-off for heavy work and CAD, and the plugins I run every day. Clone it, run one script, restart Claude Code.

## What's inside

| Path | Installs to | What it does |
|---|---|---|
| `CLAUDE.md` | `~/.claude/CLAUDE.md` | Global rules: find the crux first, work from the real code, debug by elimination, verify before claiming done, spend tokens on thinking rather than context, and route heavy work to Codex. |
| `rules/common/core.md` | `~/.claude/rules/common/core.md` | Short core rules: commit format, search for existing code before hand-rolling, tests first, immutable updates. |
| `agents/oracle.md` | `~/.claude/agents/oracle.md` | `oracle`, a read-only Fable subagent for hard calls when Codex is unavailable. |
| `hooks/hw_gate.py` | `~/.claude/hooks/hw_gate.py` | PreToolUse hook that makes Claude ask before it flashes firmware or moves a robot (see below). |
| `statusline/statusline.py` | `~/.claude/statusline.py` | Status line: folder, model and effort, context %, 5-hour and weekly usage % with reset time, session cost, caveman badge. Python, any OS, ~90 ms. |
| `skills/cad-with-codex/` | `~/.claude/skills/cad-with-codex/` | CAD loop: Codex models in Autodesk Fusion through its Fusion MCP, Claude writes the spec and reviews rendered views plus measurements until every requirement passes. |
| `settings.example.json` | (reference) | Model, effort, auto-compact window, auto mode, deny/ask rules, the hook, the status line, plugins and marketplaces. |

## Install

Requires Claude Code with the `claude` CLI on your PATH, and `python` on PATH for the hook and status line.

**Windows (PowerShell)**

```powershell
git clone https://github.com/Bhavya007-17/claude-code-setup
cd claude-code-setup
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux / WSL**

```bash
git clone https://github.com/Bhavya007-17/claude-code-setup
cd claude-code-setup
bash install.sh
```

The scripts copy the files above into `~/.claude`, back up anything they replace as `<file>.bak-<timestamp>`, add the plugin marketplaces and install the plugins at user scope. Pass `-SkipPlugins` (PowerShell) or `--skip-plugins` (bash) to copy only the files.

They never edit your `settings.json`. Copy the `statusLine`, `hooks` and `permissions` blocks you want from `settings.example.json` by hand.

## Hardware gate

`hooks/hw_gate.py` returns an "ask" decision, so Claude shows you the command and runs it once you approve:

- **Asks first:** firmware flashing or erasing (`esptool`, `idf.py flash`, `arduino-cli upload`, `pio run -t upload`, `openocd`, `st-flash`, `avrdude`, `dfu-util`, `probe-rs`, ...), ROS 2 action goals, service calls, parameter set/delete/load, lifecycle and controller switches, and publishes to motion topics (`cmd_vel`, joints, gripper, servo, motor, ...). Matches commands wrapped in `ssh` too, and the same actions through the ros-mcp server's tools.
- **Passes:** read-only commands and publishes to ordinary topics.
- **Sim sessions:** `python ~/.claude/hooks/hw_gate.py sim [hours]` turns the gate off (it asks once), `... real` turns it back on, `... status` shows it. `HW_GATE=off` in Claude Code's environment disables it entirely.
- On its own errors it asks rather than letting a call through.

It is a speed bump, not a proof: a command hidden inside a script passes. Keep velocity limits, a command timeout and a firmware watchdog on the robot, and a hardware e-stop that does not depend on ROS.

`settings.example.json` also denies sending mail through the Gmail connector and the Flux tools that spend credits. Adjust to your connectors.

## Codex for heavy work and CAD

Codex runs on a ChatGPT plan, so work handed to it does not spend Claude usage. `CLAUDE.md` tells Claude to give substantial implementation, long debugging, large refactors and second opinions to the `codex:codex-rescue` agent, then read the diff and run the check itself before accepting. For Fusion CAD, register Fusion's local MCP server (Preferences > General > API) with both tools:

```bash
codex mcp add autodesk-fusion --url http://127.0.0.1:27182/mcp
claude mcp add -s user --transport http autodesk-fusion http://127.0.0.1:27182/mcp
```

## Keeping usage down

What moved the needle when I measured my own transcripts: almost all usage was the main thread re-reading long contexts (175k tokens per request on average, some sessions 300-600k) at xhigh effort, not subagents or plugins. So the example settings use `effortLevel: high` and an Opus `autoCompactWindow` of 250k. Use `/clear` between unrelated tasks, `/effort xhigh` only for hard problems, and check `/context` and `claude plugin details <plugin>` before adding anything always-on.

## Plugins

| Plugin | Source | Why |
|---|---|---|
| `superpowers` | [obra/superpowers](https://github.com/obra/superpowers) | Process skills: brainstorming, plans, TDD, systematic debugging, verification before completion. |
| `fable-foreman` | [olsenbrands/fable-foreman](https://github.com/olsenbrands/fable-foreman) | Orchestrator mode: the lead model plans and verifies, cheaper Claude or Codex workers execute. |
| `codex` | [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) | Hand tasks, reviews and second opinions to Codex. |
| `caveman` | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Terse output mode that cuts response tokens, plus a status line badge. |
| `kicad-happy` | [aklofas/kicad-happy](https://github.com/aklofas/kicad-happy) | KiCad schematic/PCB review, EMC, SPICE, datasheets, sourcing, JLCPCB/PCBWay prep (skills only, about 3k tokens always-on). |
| `context7` | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Current library docs on demand instead of stale training data. |
| `github` | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | GitHub MCP. Needs `GITHUB_PERSONAL_ACCESS_TOKEN` in the environment. |
| `playwright` | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Browser automation for web UIs. |
| `frontend-design` | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Guidance for distinctive UI instead of template-looking defaults. |

Dropped since the first version because Claude Code now does it natively: `ralph-loop` (`/loop`, workflows), `security-guidance` (`/security-review`), `commit-commands`.

## Engineering tools I add separately

| Tool | Install | Use |
|---|---|---|
| MATLAB Agentic Toolkit | MathWorks [agentic-toolkit-installer](https://github.com/matlab/agentic-toolkit-installer): `install --disable-telemetry`, then `configure --skill-group ...` | Official MATLAB MCP server plus skills. |
| ROS MCP server | `claude mcp add -s user ros-mcp -- uvx ros-mcp@<version> --transport=stdio` | Live robot introspection over rosbridge; gated by the hook. |
| Espressif docs | `claude mcp add -s user --transport http espressif-documentation https://mcp.espressif.com/docs` | Read-only ESP-IDF documentation search. |
| KiCad 10 + `kicad-cli`, `arduino-cli` | Vendor installers | Claude drives them from the shell; uploads go through the hook. |

## Skills

These are third-party skills I upload to claude.ai (Settings > Capabilities > Skills). They are linked here rather than copied, so you get the current version and its license from the author.

| Skill | Source | Use |
|---|---|---|
| `ros2-engineering` | [dbwls99706/ros2-engineering-skills](https://github.com/dbwls99706/ros2-engineering-skills) | ROS 2 development, review and debugging. Also a Claude Code plugin: `/plugin marketplace add dbwls99706/ros2-engineering-skills`. |
| `skill-inspector` | [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) | Reviews a skill for safety before you install it. |
| `find-skills` | [vercel-labs/skills](https://github.com/vercel-labs/skills) | Finds and installs skills with `npx skills`. |
| `ruflo` | [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | Multi-agent orchestration layer for Claude Code. |

Anthropic's own skills (docx, pdf, pptx, xlsx, skill-creator and others) ship with claude.ai and need no install.

## Notes

- `oracle` runs on the `fable` model. If your plan has no Fable access, change `model: fable` to `model: opus` in `agents/oracle.md`.
- `settings.example.json` sets `"defaultMode": "auto"`, which lets Claude act without asking for each permission. Leave it out if you want the default prompts.
- The commit rule in `rules/common/core.md` says no `Co-Authored-By` trailer. Edit it if you want attribution.

## Not included

Anything personal or machine-specific: memory files, history, credentials, project transcripts, local permission allowlists, and hooks that point at apps on my machine.

## License

MIT for the files in this repo. Each linked plugin and skill keeps its own license.
