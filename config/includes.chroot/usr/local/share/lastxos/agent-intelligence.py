#!/usr/bin/env python3
"""LASTxOS Agent — Deep Intelligence Engine

This is the brain. It provides:
- Persistent memory across sessions
- Learning from every interaction
- Context-aware responses
- Knowledge base with semantic search
- User behavior profiling
- Skill discovery from patterns
- Autonomous task planning
"""

import json, os, re, sqlite3, time, hashlib
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone

DB_PATH = Path("/etc/lastxos/agent.db")
AUDIT_LOG = Path("/var/log/lastxos-agent/audit.log")

# ═══════════════════════════════════════════════════
# DATABASE SCHEMA
# ═══════════════════════════════════════════════════

SCHEMA = """
CREATE TABLE IF NOT EXISTS memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    memory_type TEXT DEFAULT 'fact',
    importance REAL DEFAULT 0.5,
    tags TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(key, memory_type)
);

CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    topic TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT DEFAULT '',
    confidence REAL DEFAULT 1.0,
    source TEXT DEFAULT 'builtin',
    created_at TEXT DEFAULT (datetime('now')),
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

CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_input TEXT NOT NULL,
    agent_action TEXT NOT NULL,
    result TEXT DEFAULT '',
    rating INTEGER,
    duration_ms INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS user_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL,
    confidence REAL DEFAULT 0.5,
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    detail TEXT,
    rating INTEGER CHECK(rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_memory_type ON memory(memory_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_cat ON knowledge(category);
CREATE INDEX IF NOT EXISTS idx_skills_cat ON skills(category);
CREATE INDEX IF NOT EXISTS idx_interactions_time ON interactions(created_at);
"""

# ═══════════════════════════════════════════════════
# BUILT-IN KNOWLEDGE (Professional Level)
# ═══════════════════════════════════════════════════

KNOWLEDGE = [
    # System administration
    ("system", "update system", "Run: sudo apt update && sudo apt upgrade -y. Updates all packages from Debian repos. Security updates can be automated with unattended-upgrades.", "update,upgrade,packages,maintenance", 1.0),
    ("system", "check disk space", "Run: df -h for filesystem usage, du -sh /* for directory sizes, ncdu for interactive analysis, baobab for GUI.", "disk,space,storage,df", 1.0),
    ("system", "monitor memory", "Run: free -h for RAM/swap, ps aux --sort=-%mem for top consumers, vmstat 1 for live stats, htop for interactive.", "memory,ram,swap,performance", 1.0),
    ("system", "network diagnostics", "Run: ip addr for interfaces, ip route for routing, ss -tlnp for listening ports, ping -c 3 8.8.8.8 for connectivity, traceroute for path.", "network,internet,ports,connectivity", 1.0),
    ("system", "security audit", "Run: lastxos-security for comprehensive check. Includes firewall, AppArmor, open ports, recent alerts, kernel hardening status.", "security,audit,health,check", 1.0),
    ("system", "view system logs", "Run: journalctl -xe for system logs, journalctl -u <service> for specific service, journalctl -p 3 for errors, dmesg for kernel.", "logs,debug,troubleshoot,journal", 1.0),
    ("system", "manage services", "Use: systemctl start/stop/enable/disable/restart/status <service>. List all: systemctl list-units --type=service.", "systemd,services,daemons,systemctl", 1.0),
    ("system", "manage users", "Use: adduser <name>, deluser <name>, usermod -aG <group> <name>, passwd <name> to change password.", "users,accounts,permissions", 1.0),
    ("system", "backup files", "Use: deja-dup for GUI backups, timeshift for system snapshots, rsync -avh /source/ /backup/ for manual sync, tar czf backup.tar.gz /path.", "backup,snapshot,recovery,restore", 1.0),
    ("system", "manage firewall", "Use: ufw status to check, ufw allow <port> to open, ufw deny <port> to close, ufw enable/disable to toggle.", "firewall,ufw,network,security", 1.0),

    # Security & penetration testing
    ("security", "scan network", "Use: nmap -sn 192.168.1.0/24 for host discovery, nmap -sV -sC <target> for service detection, nmap --top-ports 1000 <target> for quick scan.", "nmap,scan,recon,network,ports", 1.0),
    ("security", "capture packets", "Use: tcpdump -i any -w capture.pcap for full capture, tshark -r capture.pcap to analyze, wireshark for GUI analysis.", "capture,packets,network,wireshark,tcpdump", 1.0),
    ("security", "crack passwords", "Use: john --wordlist=rockyou.txt hash.txt for dictionary attack, hashcat -m 0 hash.txt rockyou.txt for GPU acceleration, hydra for online attacks.", "password,crack,john,hashcat,hydra", 1.0),
    ("security", "test web applications", "Use: sqlmap -u 'http://target/?id=1' for SQL injection, nikto -h http://target for web scan, gobuster dir -u http://target -w wordlist.txt.", "web,sqlmap,nikto,gobuster,security", 1.0),
    ("security", "analyze firmware", "Use: binwalk -e firmware.bin to extract, binwalk -B firmware.bin for signatures, foremost -i firmware.bin for file carving.", "firmware,binwalk,forensics,analysis", 1.0),
    ("security", "forensic analysis", "Use: fls -r image.dd for file listing, icat image.dd <inode> for extraction, mmls image.dd for partitions.", "forensics,sleuthkit,analysis,investigation", 1.0),
    ("security", "wireless security", "Use: aircrack-ng for WiFi auditing, reaver for WPS attacks, macchanger for MAC spoofing.", "wifi,wireless,aircrack,security", 1.0),
    ("security", "anonymity", "Use: tor for anonymous browsing, proxychains4 to route traffic, macchanger for MAC randomization.", "tor,anonymity,privacy,proxy", 1.0),

    # Development
    ("dev", "python programming", "Python 3 is pre-installed. Use python3 for scripts, pip3 install <pkg> for packages, python3 -m venv env for virtual environments.", "python,programming,code,script", 1.0),
    ("dev", "git workflow", "Use: git init to start, git add . to stage, git commit -m 'msg' to commit, git push to upload, git pull to sync, git log for history.", "git,version,control,commit", 1.0),
    ("dev", "compile programs", "Use: gcc file.c -o output for C, g++ file.cpp -o output for C++, make for Makefile projects, cargo build for Rust, go build for Go.", "compile,build,gcc,make,rust,go", 1.0),
    ("dev", "web development", "Node.js is available: node --version, npm install <pkg>, npm run dev. Python: python3 -m http.server for quick server.", "web,node,npm,server,development", 1.0),

    # Networking
    ("network", "configure wifi", "Use: nmcli device wifi list to scan, nmcli device wifi connect 'SSID' password 'pass' to connect, nmtui for TUI.", "wifi,wireless,network,nmcli", 1.0),
    ("network", "set up vpn", "Import .ovpn with nmcli connection import type openvpn file config.ovpn. Or use wireguard: wg-quick up <config>.", "vpn,openvpn,wireguard,security", 1.0),
    ("network", "share files", "Use: python3 -m http.server 8000 for quick HTTP server, rsync -avh file/ user@host:/path/ for sync, scp file user@host:/path/.", "share,transfer,http,rsync,scp", 1.0),

    # Desktop
    ("desktop", "take screenshot", "Use: scrot -o file.png for full screen, scrot -s for selection, xfce4-screenshooter for GUI with delay options.", "screenshot,capture,screen", 1.0),
    ("desktop", "manage windows", "Use: wmctrl -l to list, wmctrl -c 'title' to close, xdotool key alt+tab to switch, xdotool key super+d for desktop.", "windows,wm,xdotool,manage", 1.0),

    # Gaming
    ("gaming", "optimize gaming", "Run: lastxos-gaming for CPU/GPU performance mode. Use gamemoderun for per-game optimization, mangohud for FPS overlay.", "gaming,performance,optimization,fps", 1.0),
    ("gaming", "run windows games", "Use: wine <game.exe> for Windows games, winetricks for dependencies, Lutris for game management, Steam/Proton for modern games.", "wine,windows,games,proton,lutris", 1.0),

    # Agent
    ("agent", "use the agent", "Type 'ai <request>' for natural language, or use direct commands like 'exec', 'open', 'click', 'type'. Type 'help' for all commands.", "agent,help,command,use", 1.0),
    ("agent", "control permissions", "Use: cap <name> on/off to toggle capabilities, mode strict/normal/trusted to set safety level.", "permission,capability,security,control", 1.0),
    ("agent", "check audit log", "Use: lastxos-agent audit 50 to see recent actions. Log at /var/log/lastxos-agent/audit.log.", "audit,log,security,history", 1.0),
    ("agent", "update the system", "Use: lastxos-self-update to check GitHub for updates. Shows changelog and asks permission before applying.", "update,github,self-update,maintenance", 1.0),
]

# ═══════════════════════════════════════════════════
# BUILT-IN SKILLS (Automation Playbooks)
# ═══════════════════════════════════════════════════

SKILLS = [
    ("system_health_check", "Comprehensive system health check", "system",
     '["exec: lastxos-security", "exec: free -h", "exec: df -h /", "exec: systemctl --failed"]',
     '["sys_cmd"]', "low", "health,check,diagnose"),
    ("security_audit", "Full security audit of the system", "security",
     '["exec: lastxos-security", "exec: ss -tlnp", "exec: ufw status verbose", "exec: cat /sys/module/apparmor/parameters/enabled"]',
     '["sys_cmd"]', "low", "security,audit,review"),
    ("network_discovery", "Discover devices on the local network", "security",
     '["exec: ip route | grep default", "exec: nmap -sn $(ip route | grep default | awk \'{print $3}\')/24"]',
     '["sys_cmd"]', "medium", "network,scan,discover"),
    ("update_everything", "Update all system packages", "system",
     '["exec: sudo apt update", "exec: sudo apt upgrade -y", "exec: lastxos-security"]',
     '["sys_cmd"]', "medium", "update,upgrade,maintenance"),
    ("create_backup", "Create a system backup", "system",
     '["exec: mkdir -p ~/backups && tar czf ~/backups/backup-$(date +%Y%m%d-%H%M%S).tar.gz ~/Documents ~/Desktop ~/Pictures"]',
     '["sys_cmd"]', "low", "backup,snapshot,recovery"),
    ("clean_system", "Free disk space and clean up", "system",
     '["exec: sudo apt autoremove -y", "exec: sudo apt clean", "exec: sudo journalctl --vacuum-time=7d", "exec: df -h /"]',
     '["sys_cmd"]', "low", "clean,space,maintenance"),
    ("harden_system", "Apply security hardening", "security",
     '["exec: sudo ufw enable", "exec: sudo sysctl --system", "exec: lastxos-security"]',
     '["sys_cmd"]', "high", "harden,secure,protect"),
    ("gaming_optimize", "Optimize system for gaming", "gaming",
     '["exec: lastxos-gaming", "exec: sysctl -w vm.swappiness=10"]',
     '["sys_cmd"]', "low", "gaming,performance,fps"),
    ("port_scan", "Scan a target for open ports", "security",
     '["exec: nmap -sV --top-ports 1000 $TARGET"]',
     '["sys_cmd"]', "high", "scan,nmap,ports"),
    ("network_monitor", "Monitor network traffic", "security",
     '["exec: timeout 30 tcpdump -i any -c 100 -w /tmp/capture.pcap", "exec: echo Traffic captured to /tmp/capture.pcap"]',
     '["sys_cmd"]', "medium", "monitor,traffic,packets"),
]

# ═══════════════════════════════════════════════════
# CORE ENGINE
# ═══════════════════════════════════════════════════

def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    
    # Insert knowledge
    for cat, topic, content, tags, conf in KNOWLEDGE:
        conn.execute(
            "INSERT OR IGNORE INTO knowledge (category, topic, content, tags, confidence, source) VALUES (?,?,?,?,?,?)",
            (cat, topic, content, tags, conf, "builtin"))
    
    # Insert skills
    for name, desc, cat, steps, caps, risk, tags in SKILLS:
        conn.execute(
            "INSERT OR IGNORE INTO skills (name, description, category, steps, requires_caps, risk_level, tags) VALUES (?,?,?,?,?,?,?)",
            (name, desc, cat, steps, caps, risk, tags))
    
    conn.commit()
    conn.close()

# ── Memory System ──────────────────────────────────

def remember(key, value, memory_type="fact", importance=0.5, tags=""):
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO memory (key, value, memory_type, importance, tags, updated_at) VALUES (?,?,?,?,?,datetime('now'))",
        (key, value[:1000], memory_type, importance, tags))
    conn.commit()
    conn.close()

def recall(query=None, memory_type=None, top_k=10):
    conn = get_db()
    if query:
        rows = conn.execute(
            "SELECT * FROM memory WHERE key LIKE ? OR value LIKE ? OR tags LIKE ? ORDER BY importance DESC LIMIT ?",
            (f"%{query}%", f"%{query}%", f"%{query}%", top_k)).fetchall()
    elif memory_type:
        rows = conn.execute(
            "SELECT * FROM memory WHERE memory_type=? ORDER BY importance DESC LIMIT ?",
            (memory_type, top_k)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM memory ORDER BY importance DESC LIMIT ?", (top_k,)).fetchall()
    conn.close()
    return rows

# ── Knowledge System ───────────────────────────────

def search_knowledge(query, top_k=5):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM knowledge WHERE topic LIKE ? OR content LIKE ? OR tags LIKE ? ORDER BY confidence DESC LIMIT ?",
        (f"%{query}%", f"%{query}%", f"%{query}%", top_k)).fetchall()
    conn.close()
    return rows

# ── Skill System ───────────────────────────────────

def find_skill(query):
    conn = get_db()
    keywords = set(re.findall(r'\w+', query.lower()))
    rows = conn.execute("SELECT * FROM skills").fetchall()
    best, score = None, 0
    for row in rows:
        tags = set((row["tags"] or "").lower().split(","))
        desc = set((row["description"] or "").lower().split())
        name = set(row["name"].lower().split("_"))
        s = len(keywords & tags) * 2 + len(keywords & desc) + len(keywords & name) * 1.5
        if s > score:
            score, best = s, row
    conn.close()
    return best if score >= 2 else None

def record_skill_use(skill_name):
    conn = get_db()
    conn.execute("UPDATE skills SET use_count = use_count + 1, last_used = datetime('now') WHERE name = ?", (skill_name,))
    conn.commit()
    conn.close()

# ── Interaction Tracking ───────────────────────────

def record_interaction(user_input, agent_action, result="", duration_ms=0):
    conn = get_db()
    conn.execute(
        "INSERT INTO interactions (user_input, agent_action, result, duration_ms) VALUES (?,?,?,?)",
        (user_input[:500], agent_action[:500], result[:500], duration_ms))
    conn.commit()
    conn.close()

def get_interaction_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
    avg_duration = conn.execute("SELECT AVG(duration_ms) FROM interactions").fetchone()[0] or 0
    top_actions = conn.execute(
        "SELECT agent_action, COUNT(*) as cnt FROM interactions GROUP BY agent_action ORDER BY cnt DESC LIMIT 5").fetchall()
    conn.close()
    return {"total": total, "avg_duration": round(avg_duration), "top_actions": top_actions}

# ── User Profiling ─────────────────────────────────

def update_profile(key, value, confidence=0.5):
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO user_profile (key, value, confidence, updated_at) VALUES (?,?,?,datetime('now'))",
        (key, value[:500], confidence))
    conn.commit()
    conn.close()

def get_profile():
    conn = get_db()
    rows = conn.execute("SELECT * FROM user_profile ORDER BY confidence DESC").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}

# ── Learning from Feedback ─────────────────────────

def learn_from_feedback(action, rating, comment=""):
    conn = get_db()
    conn.execute(
        "INSERT INTO feedback (action, detail, rating, comment) VALUES (?,?,?,?)",
        (action, comment[:500], rating, comment[:500]))
    conn.commit()
    conn.close()
    
    # Adjust confidence based on rating
    if rating >= 4:
        remember(f"preferred:{action}", "user likes this", "preference", 0.8)
    elif rating <= 2:
        remember(f"avoid:{action}", "user dislikes this", "preference", 0.7)

# ── Pattern Mining ─────────────────────────────────

def mine_patterns(min_support=2):
    conn = get_db()
    actions = [r["agent_action"] for r in conn.execute(
        "SELECT agent_action FROM interactions ORDER BY id").fetchall()]
    conn.close()
    
    patterns = Counter(actions)
    return [{"action": a, "count": c, "frequency": c/max(len(actions),1)}
            for a, c in patterns.most_common(10) if c >= min_support]

# ── Recommendations ────────────────────────────────

def recommend_actions():
    conn = get_db()
    hour = datetime.now().hour
    
    # Time-based recommendations
    time_recs = {
        range(6, 10): ["update system", "check security"],
        range(10, 14): ["run security audit", "check network", "code"],
        range(14, 18): ["code", "test", "deploy"],
        range(18, 22): ["gaming mode", "media", "backup"],
        range(22, 6): ["security check", "update", "clean system"],
    }
    recs = []
    for hours, actions in time_recs.items():
        if hour in hours:
            recs.extend(actions)
    
    # Pattern-based recommendations
    patterns = mine_patterns()
    for p in patterns[:3]:
        recs.append(p["action"])
    
    conn.close()
    return list(set(recs))[:5]

# ── Session Context ────────────────────────────────

class SessionContext:
    def __init__(self):
        self.history = []
        self.working = {}
        self.start_time = time.time()
    
    def add(self, role, content):
        self.history.append({"role": role, "content": content[:500], "ts": time.time()})
        if len(self.history) > 50:
            self.history = self.history[-50:]
    
    def set(self, key, value):
        self.working[key] = value
    
    def get(self, key, default=None):
        return self.working.get(key, default)
    
    def summary(self):
        return {
            "turns": len(self.history),
            "duration": round(time.time() - self.start_time),
            "keys": list(self.working.keys()),
            "recent": [h["content"][:80] for h in self.history[-5:]]
        }

# ═══════════════════════════════════════════════════
# INITIALIZE
# ═══════════════════════════════════════════════════

def initialize():
    init_db()
    return SessionContext()
