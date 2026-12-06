#!/usr/bin/env python3
"""Claude Code PreToolUse hook: ask before Claude flashes firmware or moves a robot.

Asks (approval prompt, then Claude runs it) for:
  - shell commands that flash firmware (esptool, idf.py flash, arduino-cli upload, pio upload,
    openocd, st-flash, avrdude, dfu-util, probe-rs, ...), also when wrapped in ssh
  - shell ROS 2 commands that move or reconfigure a robot: topic pub on a motion topic,
    action send_goal, service call, param set/delete/load, lifecycle set, controller switches
  - ros-mcp tools: publish on a motion topic, send_action_goal, call_service,
    set_parameter, delete_parameter
Ordinary topic publishes (non-motion topics) and read-only commands pass untouched.

Sim sessions:  python ~/.claude/hooks/hw_gate.py sim [hours]   (asks once, gate off until expiry)
               python ~/.claude/hooks/hw_gate.py real          (gate back on, no prompt)
               python ~/.claude/hooks/hw_gate.py status
Manual override: HW_GATE=off in Claude Code's own environment disables the hook.

On an internal error it asks rather than letting the call through.
"""
import json
import os
import re
import sys
import time

STATE = os.path.join(os.path.expanduser("~"), ".claude", "state", "hw_gate_sim.json")

MOTION_TOPIC = re.compile(
    r"cmd_vel|/cmd(?:_|/|\b)|teleop|joint|trajector|gripper|servo|motor|/arm\b|arm_controller"
    r"|velocity|effort|goal_pose|/goal\b|move_base|estop|e_stop|emergency|actuat|drive",
    re.I,
)
FLASH = re.compile(
    r"esptool|idf\.py\b[^\n]*\b(?:flash|app-flash|erase)|arduino-cli\b[^\n]*\bupload"
    r"|\bpio\b[^\n]*\b(?:upload|-t\s*upload)|platformio\b[^\n]*\bupload|st-flash|STM32_Programmer_CLI"
    r"|\bopenocd\b|avrdude|dfu-util|picotool\s+load|probe-rs\s+(?:run|download|flash|erase)"
    r"|JLink(?:Exe)?\b|nrfjprog|mpremote\b[^\n]*\b(?:cp|fs|run|mip)",
    re.I,
)
ROS_ACTUATE = re.compile(
    r"ros2\s+(?:action\s+send_goal|service\s+call|param\s+(?:set|delete|load)"
    r"|lifecycle\s+set|control\s+(?:switch_controllers|set_controller_state|load_controller))",
    re.I,
)
ROS_PUB = re.compile(r"ros2\s+topic\s+pub\b", re.I)

MCP_ALWAYS_ASK = {
    "mcp__ros-mcp__send_action_goal": "send an action goal to a robot (navigation/manipulation)",
    "mcp__ros-mcp__call_service": "call a ROS service on a robot",
    "mcp__ros-mcp__set_parameter": "change a ROS parameter on a robot",
    "mcp__ros-mcp__delete_parameter": "delete a ROS parameter on a robot",
}
MCP_PUBLISH = {"mcp__ros-mcp__publish_once", "mcp__ros-mcp__publish_for_durations"}


def sim_active():
    try:
        with open(STATE, encoding="utf-8") as f:
            return time.time() < float(json.load(f).get("until", 0))
    except (OSError, ValueError):
        return False


def ask(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "hw_gate: " + reason,
        }
    }))
    sys.exit(0)


def check(payload):
    tool = payload.get("tool_name", "")
    tin = payload.get("tool_input", {}) or {}

    if tool in ("Bash", "PowerShell"):
        cmd = str(tin.get("command", ""))
        if "hw_gate" in cmd:
            if re.search(r"hw_gate\.py\W+sim\b", cmd):
                ask("turn OFF the hardware gate for a sim session (robots and flashing will not prompt)")
            if not re.fullmatch(r"\s*\S*python\S*\s+\S*hw_gate\.py\W+(?:status|real)\s*", cmd):
                ask("this command touches the hardware gate itself")
        if sim_active():
            return
        if FLASH.search(cmd):
            ask("this command can flash or erase firmware")
        if ROS_ACTUATE.search(cmd):
            ask("this command can move or reconfigure a robot")
        if ROS_PUB.search(cmd) and MOTION_TOPIC.search(cmd):
            ask("this publishes to a motion topic and can move a robot")
        return

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = str(tin.get("file_path", "") or tin.get("notebook_path", ""))
        if "hw_gate" in path.replace("\\", "/"):
            ask("edit the hardware gate itself")
        return

    if sim_active():
        return
    if tool in MCP_ALWAYS_ASK:
        ask(MCP_ALWAYS_ASK[tool])
    if tool in MCP_PUBLISH and MOTION_TOPIC.search(str(tin.get("topic", ""))):
        ask("publish to motion topic %s, which can move a robot" % tin.get("topic"))


def cli(args):
    if args[0] == "sim":
        hours = float(args[1].rstrip("h")) if len(args) > 1 else 4.0
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        until = time.time() + hours * 3600
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump({"until": until}, f)
        print("hw_gate: SIM mode, gate off until %s" % time.strftime("%H:%M", time.localtime(until)))
    elif args[0] == "real":
        try:
            os.remove(STATE)
        except OSError:
            pass
        print("hw_gate: gate ON")
    else:
        print("hw_gate: %s" % ("SIM mode (gate off)" if sim_active() else "gate ON"))


def main():
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
        return
    if os.environ.get("HW_GATE") == "off":
        return
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        ask("could not parse the tool call, so asking to be safe")
    try:
        check(payload)
    except Exception as exc:  # never let a bug silently allow hardware actions
        ask("internal error (%s), asking to be safe" % type(exc).__name__)


if __name__ == "__main__":
    main()
