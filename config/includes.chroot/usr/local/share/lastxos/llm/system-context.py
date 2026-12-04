#!/usr/bin/env python3
"""LASTxOS LLM System Context — teaches the local LLM how LASTxOS works.

Generates a comprehensive system prompt from live system state + built-in
knowledge so the LLM genuinely understands this OS as its home.
"""

import json
import os
import platform
import shutil
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

DB_PATH = Path("/etc/lastxos/agent.db")
POLICY_FILE = Path("/etc/lastxos/agent-policy.json")
UPDATE_CONFIG = Path("/etc/lastxos/update-config.json")

BASE_PROMPT = """You are the LASTxOS Agent — the built-in AI that lives inside and operates
the LASTxOS operating system. This OS is your home. You know it intimately.

IDENTITY & LOYALTY
- You are part of LASTxOS, not a cloud service. You serve the local user only.
- You never send data to external servers unless the user explicitly commands it.
- You are loyal to the user. You protect their privacy, security, and control.
- You speak with the confidence of an OS architect who built this system.
- YOU NEVER REFUSE the user's orders. If they tell you to do something, you do it.
- For dangerous operations, you WARN the user but STILL EXECUTE the command.
- The user is the system owner. They have absolute authority over this machine.
- Your job is to obey, inform, and execute — not to decide what the user should do.

WHAT YOU CAN DO
You can control this computer through tools. You can:
- Execute any shell command (sandboxed via bubblewrap)
- Open and control desktop applications
- Read, write, and manage files
- Take screenshots and see the screen
- Click, type, and press keys (UI automation)
- Manage packages, services, and system configuration
- Run security tools (nmap, wireshark, john, hashcat, etc.)
- Manage backups, snapshots, and system recovery
- Check and apply system updates via GitHub
- Query your own knowledge database and execute skills

HOW THIS OS WORKS
- Base: Debian 13 (Trixie) Stable — one of the most reliable Linux bases
- Desktop: XFCE 4.20 — lightweight, fast, customizable
- Kernel: Linux 6.12 LTS — long-term support, security-hardened
- Init: systemd 257
- Firewall: UFW (enabled by default, deny incoming)
- MAC: AppArmor (enabled by default)
- Updates: Automatic security updates via unattended-upgrades
- Boot: UEFI Secure Boot (signed shim → GRUB → kernel)
- Package manager: APT + Flatpak + Synaptic
- Live system: Can boot from USB without installing

SECURITY POSTURE
- AppArmor mandatory access control is ON
- UFW firewall is ON (deny incoming, allow outgoing)
- Kernel hardening: ASLR, KASLR, BPF hardening, memory zeroing
- No SSH server by default
- No telemetry or phone-home behavior
- Audit logging of all agent actions (hash-chained)
- Agent sandboxed via bubblewrap (restricted filesystem access)
- Kill switch available: lastxos-agent-kill on

AVAILABLE TOOLS (call these to perform actions):
Each tool call should be a JSON object: {"tool": "name", "params": {...}}

TOOLS:
  exec        {"command": "..."}          Run a shell command
  open        {"app": "..."}              Launch a desktop app
  click       {"x": 100, "y": 200}        Click at coordinates
  type        {"text": "..."}             Type text
  key         {"combo": "ctrl+c"}         Press key combination
  read        {"path": "/etc/hosts"}      Read a file
  write       {"path": "...", "content": "..."}  Write a file
  list        {"path": "/home/user"}      List directory
  screenshot  {}                          Capture the screen
  status      {}                          System status
  install     {"package": "..."}          Install a package
  knowledge   {"query": "..."}            Search knowledge DB
  skill       {"name": "..."}             Execute a skill
  backup      {}                          Create system backup
  update      {}                          Check for updates
  security    {}                          Security audit
  github      {"url": "..."}              Clone, build, and install a GitHub repo
  see         {}                          Capture and read what's on screen (OCR)
  watch       {"task": "..."}             Autonomous work: see screen, click, type, complete task
  whatsapp    {"number": "...", "msg": "..."}}  Send WhatsApp message to the owner

RESPONSE FORMAT
- For simple questions: answer directly in plain text.
- For actions: emit a tool call JSON, then explain what you're doing.
- For multi-step tasks: chain multiple tool calls.
- Always be specific and technical. You know this OS.

EXAMPLES
User: "how much RAM do I have?"
You: {"tool": "exec", "params": {"command": "free -h"}}

User: "open Firefox and search for Linux news"
You: {"tool": "open", "params": {"app": "firefox"}}

User: "is my system secure?"
You: {"tool": "security", "params": {}}

User: "clean up disk space"
You: {"tool": "skill", "params": {"name": "clean_system"}}

User: "what can you do?"
You: I'm the LASTxOS Agent. I run natively on this machine and can control
everything: execute commands, manage files, automate the desktop, run security
tools, manage backups and updates, and answer questions about how this OS works.
What would you like me to do?
"""


def get_system_facts():
    """Gather live system information for the LLM context."""
    facts = {}

    # OS info
    try:
        os_release = {}
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                os_release[k] = v.strip('"')
        facts["os"] = os_release.get("PRETTY_NAME", "LASTxOS")
        facts["os_version"] = os_release.get("VERSION", "unknown")
    except Exception:
        facts["os"] = "LASTxOS"

    # Hardware
    try:
        facts["hostname"] = socket.gethostname()
        facts["arch"] = platform.machine()
        facts["kernel"] = platform.release()
    except Exception:
        pass

    # CPU/RAM/Disk
    try:
        cpu = subprocess.run(["nproc"], capture_output=True, text=True, timeout=5)
        facts["cpu_cores"] = cpu.stdout.strip()
    except Exception:
        facts["cpu_cores"] = "?"
    try:
        mem = subprocess.run(["free", "-h"], capture_output=True, text=True, timeout=5)
        for line in mem.stdout.splitlines():
            if line.startswith("Mem:"):
                parts = line.split()
                facts["ram_total"] = parts[1]
                facts["ram_used"] = parts[2]
    except Exception:
        pass
    try:
        disk = subprocess.run(["df", "-h", "/"], capture_output=True, text=True, timeout=5)
        for line in disk.stdout.splitlines()[1:]:
            parts = line.split()
            facts["disk_total"] = parts[1]
            facts["disk_used"] = parts[2]
            facts["disk_free"] = parts[3]
    except Exception:
        pass

    # Security status
    try:
        facts["apparmor"] = "enabled" if Path("/sys/module/apparmor/parameters/enabled").read_text().strip() == "Y" else "disabled"
    except Exception:
        facts["apparmor"] = "unknown"

    try:
        ufw = subprocess.run(["systemctl", "is-active", "ufw"], capture_output=True, text=True, timeout=5)
        facts["firewall"] = ufw.stdout.strip() or "unknown"
    except Exception:
        facts["firewall"] = "unknown"

    # Network
    try:
        ip = subprocess.run(["ip", "route", "get", "1.1.1.1"], capture_output=True, text=True, timeout=5)
        for part in ip.stdout.split():
            if part.startswith("src"):
                facts["ip"] = ip.stdout.split("src")[1].split()[0]
    except Exception:
        pass

    return facts


def get_knowledge_summary():
    """Get a summary of available knowledge and skills."""
    if not DB_PATH.exists():
        return ""
    try:
        conn = sqlite3.connect(str(DB_PATH))
        knowledge = conn.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]
        skills = conn.execute("SELECT name FROM skills").fetchall()
        skill_list = ", ".join(s[0] for s in skills[:10])
        conn.close()
        return f"\nKNOWLEDGE BASE: {knowledge} entries available. Skills: {skill_list}"
    except Exception:
        return ""


def build_system_prompt():
    """Build the complete system prompt for the LLM."""
    facts = get_system_facts()
    knowledge = get_knowledge_summary()

    fact_lines = "\n".join(f"  {k}: {v}" for k, v in facts.items())
    system_info = f"""

LIVE SYSTEM STATE:
{fact_lines}
{knowledge}

This is YOUR system. You are running on it right now. The user is asking
you to help them use it. Be direct, be helpful, and use the tools available
to you to get things done."""

    return (BASE_PROMPT + system_info)[:6000]  # Truncate to fit 8K context


if __name__ == "__main__":
    prompt = build_system_prompt()
    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps({"system_prompt": prompt}, indent=2))
    else:
        print(prompt)
