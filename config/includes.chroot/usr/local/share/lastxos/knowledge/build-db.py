#!/usr/bin/env python3
"""Build and manage the LASTxOS agent knowledge database (SQLite)."""

import json
import os
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path("/etc/lastxos/agent.db")
KNOWLEDGE_DIR = Path("/usr/local/share/lastxos/knowledge")
SKILLS_DIR = Path("/usr/local/share/lastxos/skills")

SCHEMA = """
CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    topic TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT DEFAULT '',
    confidence REAL DEFAULT 1.0,
    source TEXT DEFAULT 'builtin',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(category, topic)
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    steps TEXT NOT NULL,
    requires_caps TEXT DEFAULT '[]',
    risk_level TEXT DEFAULT 'low',
    tags TEXT DEFAULT '',
    use_count INTEGER DEFAULT 0,
    last_used TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    memory_type TEXT DEFAULT 'fact',
    importance REAL DEFAULT 0.5,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(key, memory_type)
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    detail TEXT,
    rating INTEGER CHECK(rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    schedule TEXT NOT NULL,
    command TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    last_run TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    config TEXT NOT NULL,
    is_active INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS update_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL,
    source TEXT NOT NULL,
    changelog TEXT,
    status TEXT NOT NULL,
    applied_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_knowledge_cat ON knowledge(category);
CREATE INDEX IF NOT EXISTS idx_knowledge_topic ON knowledge(topic);
CREATE INDEX IF NOT EXISTS idx_skills_cat ON skills(category);
CREATE INDEX IF NOT EXISTS idx_memory_type ON memory(memory_type);
CREATE INDEX IF NOT EXISTS idx_feedback_rating ON feedback(rating);
"""

# ── built-in knowledge base ──────────────────────────────────────────────────
BUILTIN_KNOWLEDGE = [
    # System administration
    ("system", "update system", "Run: sudo apt update && sudo apt upgrade -y. This updates all installed packages from Debian repositories.", "update,upgrade,packages", 1.0),
    ("system", "check disk space", "Run: df -h for filesystem usage, du -sh /* for directory sizes, ncdu for interactive analysis.", "disk,space,storage", 1.0),
    ("system", "check memory", "Run: free -h for RAM/swap usage, ps aux --sort=-%mem for top memory consumers, vmstat 1 for live stats.", "memory,ram,swap", 1.0),
    ("system", "check network", "Run: ip addr for interfaces, ip route for routing, ss -tlnp for listening ports, ping -c 3 8.8.8.8 for connectivity.", "network,internet,ports", 1.0),
    ("system", "check security status", "Run: lastxos-doctor for comprehensive security health check including AppArmor, firewall, updates, and services.", "security,health,check", 1.0),
    ("system", "view logs", "Run: journalctl -xe for system logs, journalctl -u <service> for specific service, tail -f /var/log/syslog for live.", "logs,debug,troubleshoot", 1.0),
    ("system", "manage services", "Use: systemctl start/stop/enable/disable/restart/status <service>. Check status with systemctl list-units --type=service.", "systemd,services,daemons", 1.0),
    ("system", "manage users", "Use: adduser <name>, deluser <name>, usermod -aG <group> <name>, passwd <name> to change password.", "users,accounts,permissions", 1.0),
    ("system", "backup files", "Use: deja-dup for GUI backups, timeshift for system snapshots, rsync -avh /source/ /backup/ for manual sync.", "backup,snapshot,recovery", 1.0),
    ("system", "manage firewall", "Use: ufw status to check, ufw allow <port> to open, ufw deny <port> to close, ufw enable/disable to toggle.", "firewall,ufw,network,security", 1.0),

    # Security
    ("security", "scan network", "Use: nmap -sn 192.168.1.0/24 for host discovery, nmap -sV -sC <target> for service detection, nmap --top-ports 1000 <target>.", "nmap,scan,recon,network", 1.0),
    ("security", "capture packets", "Use: tcpdump -i any -w capture.pcap for full capture, tshark -r capture.pcap to analyze, wireshark for GUI.", "capture,packets,network,wireshark", 1.0),
    ("security", "crack passwords", "Use: john --wordlist=rockyou.txt hash.txt for dictionary attack, hashcat -m 0 hash.txt rockyou.txt for GPU acceleration.", "password,crack,john,hashcat", 1.0),
    ("security", "test web applications", "Use: sqlmap -u 'http://target/?id=1' for SQL injection, nikto -h http://target for web scan, gobuster dir -u http://target -w wordlist.txt.", "web,sqlmap,nikto,gobuster", 1.0),
    ("security", "analyze firmware", "Use: binwalk -e firmware.bin to extract, binwalk -B firmware.bin for signatures, foremost -i firmware.bin for file carving.", "firmware,binwalk,forensics", 1.0),
    ("security", "forensic analysis", "Use: fls -r image.dd for file listing, icat image.dd <inode> for extraction, mmls image.dd for partitions.", "forensics,sleuthkit,analysis", 1.0),
    ("security", "secure the system", "1) Enable UFW: ufw enable. 2) Verify AppArmor: aa-status. 3) Install updates: apt upgrade. 4) Check open ports: ss -tlnp. 5) Disable unused services.", "harden,secure,lockdown", 1.0),

    # Development
    ("dev", "python programming", "Python 3 is pre-installed. Use python3 for scripts, pip3 install <pkg> for packages, python3 -m venv env for virtual environments.", "python,programming,code", 1.0),
    ("dev", "git workflow", "Use: git init to start, git add . to stage, git commit -m 'msg' to commit, git push to upload, git pull to sync.", "git,version,control", 1.0),
    ("dev", "compile programs", "Use: gcc file.c -o output for C, g++ file.cpp -o output for C++, make for Makefile projects, cargo build for Rust.", "compile,build,gcc,make", 1.0),
    ("dev", "web development", "Node.js is available: node --version, npm install <pkg>, npm run dev. Python: python3 -m http.server for quick server.", "web,node,npm,server", 1.0),

    # Networking
    ("network", "configure wifi", "Use: nmcli device wifi list to scan, nmcli device wifi connect 'SSID' password 'pass' to connect, nmtui for TUI.", "wifi,wireless,network,nmcli", 1.0),
    ("network", "set up vpn", "Import .ovpn with nmcli connection import type openvpn file config.ovpn. Or use wireguard: wg-quick up <config>.", "vpn,openvpn,wireguard", 1.0),
    ("network", "share files", "Use: python3 -m http.server 8000 for quick HTTP server, rsync -avh file/ user@host:/path/ for sync, scp file user@host:/path/.", "share,transfer,http,rsync", 1.0),

    # Desktop
    ("desktop", "take screenshot", "Use: scrot -o file.png for full screen, scrot -s for selection, xfce4-screenshooter for GUI with delay options.", "screenshot,capture,screen", 1.0),
    ("desktop", "manage windows", "Use: wmctrl -l to list, wmctrl -c 'title' to close, xdotool key alt+tab to switch, xdotool key super+d for desktop.", "windows,wm,xdotool", 1.0),
    ("desktop", "customize theme", "Use: xfce4-appearance-settings for GTK theme, xfwm4-settings for window theme, xfce4-panel-settings for panel.", "theme,customize,appearance", 1.0),

    # Windows compatibility
    ("windows", "run windows apps", "Use: wine <program.exe> to run Windows apps, winetricks to install dependencies, Bottles (via Flatpak) for managed prefixes.", "wine,windows,compatibility", 1.0),
    ("windows", "game on linux", "Install Steam via Flatpak, enable Proton in Steam settings. Use gamemoderun for performance, mangohud for FPS overlay.", "gaming,steam,proton", 1.0),

    # Agent
    ("agent", "use the agent", "Type 'ai <request>' for natural language, or use direct commands like 'exec', 'open', 'click', 'type'. Type 'help' for all commands.", "agent,help,command", 1.0),
    ("agent", "control permissions", "Use: cap <name> on/off to toggle capabilities, mode strict/normal/trusted to set safety level. See agent-policy.json for details.", "permission,capability,security", 1.0),
    ("agent", "check audit log", "Use: lastxos-agent audit 50 to see recent actions. Log at /var/log/lastxos-agent/audit.log. Kill switch: lastxos-agent-kill on/off.", "audit,log,security", 1.0),
    ("agent", "update the system", "Use: lastxos-self-update to check GitHub for updates. The agent will show changelog and ask permission before applying.", "update,github,self-update", 1.0),
]

# ── built-in skills ──────────────────────────────────────────────────────────
BUILTIN_SKILLS = [
    ("system_health_check", "Comprehensive system health check", "system",
     '["exec: lastxos-doctor", "exec: free -h", "exec: df -h /", "exec: systemctl --failed"]',
     '["sys_cmd"]', "low", "health,check,diagnose"),
    ("security_audit", "Full security audit of the system", "security",
     '["exec: lastxos-doctor", "exec: ss -tlnp", "exec: ufw status verbose", "exec: aa-status", "exec: lastxos-agent audit 20"]',
     '["sys_cmd"]', "low", "security,audit,review"),
    ("network_discovery", "Discover devices on the local network", "security",
     '["exec: ip route | grep default", "exec: nmap -sn $(ip route | grep default | awk \'{print $3}\')/24"]',
     '["sys_cmd"]', "medium", "network,scan,discover"),
    ("update_everything", "Update all system packages and firmware", "system",
     '["exec: sudo apt update", "exec: sudo apt upgrade -y", "exec: sudo fwupdmgr get-updates", "exec: lastxos-doctor"]',
     '["sys_cmd", "pkg_manage"]', "medium", "update,upgrade,maintenance"),
    ("create_backup", "Create a system backup with Timeshift", "system",
     '["exec: pkexec timeshift --create --comments \\"Auto backup\\"", "exec: pkexec timeshift --list"]',
     '["sys_cmd"]', "low", "backup,snapshot,recovery"),
    ("clean_system", "Free disk space and clean up packages", "system",
     '["exec: sudo apt autoremove -y", "exec: sudo apt clean", "exec: sudo journalctl --vacuum-time=7d", "exec: df -h /"]',
     '["sys_cmd"]', "low", "clean,space,maintenance"),
    ("harden_system", "Apply security hardening measures", "security",
     '["exec: sudo ufw enable", "exec: sudo sysctl --system", "exec: lastxos-doctor"]',
     '["sys_cmd", "system_ctl"]', "high", "harden,secure,protect"),
    ("setup_dev_env", "Set up a development environment", "dev",
     '["exec: sudo apt install -y build-essential python3-pip python3-venv git", "exec: pip3 install --user black flake8 pytest", "exec: git config --global init.defaultBranch main"]',
     '["sys_cmd", "pkg_manage"]', "low", "dev,programming,setup"),
    ("port_scan_target", "Scan a target for open ports and services", "security",
     '["exec: nmap -sV -sC --top-ports 1000 $TARGET", "exec: nmap -O $TARGET"]',
     '["sys_cmd"]', "high", "scan,nmap,ports"),
    ("capture_traffic", "Capture and analyze network traffic", "security",
     '["exec: timeout 30 tcpdump -i any -w /tmp/capture-$(date +%s).pcap -c 1000", "exec: tshark -r /tmp/capture-*.pcap -q -z io,stat,0"]',
     '["sys_cmd"]', "medium", "capture,traffic,packets"),
]

def build_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript(SCHEMA)

    # Insert built-in knowledge
    for cat, topic, content, tags, conf in BUILTIN_KNOWLEDGE:
        conn.execute(
            "INSERT OR IGNORE INTO knowledge (category, topic, content, tags, confidence, source) VALUES (?,?,?,?,?,?)",
            (cat, topic, content, tags, conf, "builtin"),
        )

    # Insert built-in skills
    for name, desc, cat, steps, caps, risk, tags in BUILTIN_SKILLS:
        conn.execute(
            "INSERT OR IGNORE INTO skills (name, description, category, steps, requires_caps, risk_level, tags) VALUES (?,?,?,?,?,?,?)",
            (name, desc, cat, steps, caps, risk, tags),
        )

    # Default profiles
    profiles = [
        ("minimal", "Minimal security — basic protection",
         '{"mode":"strict","caps":{"fs_read":true,"fs_write":false,"sys_cmd":false,"ui_auto":false,"app_launch":false,"net_access":false,"pkg_manage":false,"system_ctl":false}}'),
        ("standard", "Standard desktop — balanced security and usability",
         '{"mode":"normal","caps":{"fs_read":true,"fs_write":true,"sys_cmd":true,"ui_auto":true,"app_launch":true,"net_access":false,"pkg_manage":false,"system_ctl":false}}'),
        ("power_user", "Power user — full local control",
         '{"mode":"normal","caps":{"fs_read":true,"fs_write":true,"sys_cmd":true,"ui_auto":true,"app_launch":true,"net_access":true,"pkg_manage":true,"system_ctl":true}}'),
        ("pentester", "Penetration testing — security toolkit focus",
         '{"mode":"normal","caps":{"fs_read":true,"fs_write":true,"sys_cmd":true,"ui_auto":true,"app_launch":true,"net_access":true,"pkg_manage":true,"system_ctl":true}}'),
    ]
    for name, desc, config in profiles:
        conn.execute(
            "INSERT OR IGNORE INTO profiles (name, description, config) VALUES (?,?,?)",
            (name, desc, config),
        )

    conn.commit()
    conn.close()
    os.chmod(DB_PATH, 0o600)
    print(f"Database built: {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))
    for table in ("knowledge", "skills", "profiles"):
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count} entries")
    conn.close()


def query_knowledge(search_term):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM knowledge WHERE topic LIKE ? OR content LIKE ? OR tags LIKE ? ORDER BY confidence DESC LIMIT 10",
        (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"),
    ).fetchall()
    conn.close()
    return rows


def query_skills(search_term):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM skills WHERE name LIKE ? OR description LIKE ? OR tags LIKE ? ORDER BY use_count DESC LIMIT 10",
        (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"),
    ).fetchall()
    conn.close()
    return rows


def save_memory(key, value, memory_type="fact", importance=0.5):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO memory (key, value, memory_type, importance, updated_at) VALUES (?,?,?,?,datetime('now'))",
        (key, value, memory_type, importance),
    )
    conn.commit()
    conn.close()


def get_memory(memory_type=None):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    if memory_type:
        rows = conn.execute("SELECT * FROM memory WHERE memory_type=? ORDER BY importance DESC", (memory_type,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM memory ORDER BY importance DESC").fetchall()
    conn.close()
    return rows


def log_feedback(action, detail, rating, comment=""):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT INTO feedback (action, detail, rating, comment) VALUES (?,?,?,?)",
        (action, detail, rating, comment),
    )
    conn.commit()
    conn.close()


def log_update(version, source, changelog, status):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT INTO update_log (version, source, changelog, status) VALUES (?,?,?,?)",
        (version, source, changelog, status),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    build_db()
