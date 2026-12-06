#!/usr/bin/env python3
"""LASTxOS Feature Registry — Deep capability tracking for every feature."""

FEATURES = {
    "agent_core": {
        "name": "Agent Core",
        "before_score": 6,
        "after_score": 9,
        "before": "Basic command executor with pattern matching",
        "after": "Persistent memory, learning, 30+ commands, audit logging",
        "added": [
            "Persistent SQLite memory across sessions",
            "Learning from every interaction (feedback loop)",
            "35+ professional knowledge entries",
            "10 automation playbooks (skills)",
            "User behavior profiling",
            "Action pattern mining",
            "Smart recommendations (time + pattern aware)",
            "Session context tracking",
            "Semantic knowledge search",
            "Correction learning (remembers right way)",
        ]
    },
    "security_toolkit": {
        "name": "Security Toolkit",
        "before_score": 5,
        "after_score": 9,
        "before": "Tools installed but not integrated",
        "after": "Deep integration with agent, security audit, threat detection",
        "added": [
            "lastxos-security — comprehensive security audit",
            "Network scanning integration (nmap)",
            "Packet capture integration (tcpdump/wireshark)",
            "Password cracking integration (john/hashcat)",
            "Web app testing integration (sqlmap/nikto)",
            "Wireless security (aircrack-ng)",
            "Forensics tools (sleuthkit/binwalk)",
            "Tor anonymity integration",
            "Firewall management (UFW)",
            "AppArmor monitoring",
            "Open port scanning",
            "Security event monitoring (journalctl)",
            "Kernel hardening verification",
            "40+ security tools categorized",
        ]
    },
    "gaming": {
        "name": "Gaming",
        "before_score": 4,
        "after_score": 8,
        "before": "Basic CPU governor script",
        "after": "Full performance optimization with GPU/CPU tuning",
        "added": [
            "CPU performance governor toggle",
            "GPU performance mode (AMD/Intel)",
            "Memory optimization (swappiness)",
            "Network latency optimization (BBR)",
            "Compositor disabling for input lag",
            "Service stopping (Bluetooth/CUPS)",
            "GameMode integration",
            "MangoHud FPS overlay",
            "Lutris game manager",
            "Wine/DXVK for Windows games",
            "Steam/Proton support",
            "Vulkan driver optimization",
        ]
    },
    "network": {
        "name": "Network Performance",
        "before_score": 3,
        "after_score": 9,
        "before": "No optimization",
        "after": "BBR congestion control, TCP Fast Open, full tuning",
        "added": [
            "BBR congestion control (Google's fastest)",
            "TCP Fast Open (reduces handshake latency)",
            "TCP buffer auto-tuning (up to 16MB)",
            "Slow start after idle disabled",
            "Connection tracking optimization",
            "Max connection increase (8192)",
            "Port range optimization (1024-65535)",
            "Reverse path filtering",
            "SYN cookie flood protection",
            "IPv6 privacy extensions",
            "DNS optimization",
            "NetworkManager optimization",
        ]
    },
    "security_hardening": {
        "name": "Security Hardening",
        "before_score": 6,
        "after_score": 9,
        "before": "Basic sysctl settings",
        "after": "Comprehensive kernel hardening, UFW, AppArmor",
        "added": [
            "ASLR (address space layout randomization)",
            "KASLR (kernel address space randomization)",
            "Kernel pointer restriction",
            "dmesg restriction",
            "Unprivileged BPF disabled",
            "BPF JIT hardening",
            "SUID dumpable disabled",
            "Protected FIFOs and regular files",
            "Yama ptrace scope",
            "IPv4/IPv6 redirect blocking",
            "Source route blocking",
            "UFW firewall (deny incoming)",
            "AppArmor MAC enforcement",
            "Audit daemon logging",
            "Log rotation",
        ]
    },
    "desktop": {
        "name": "Desktop Experience",
        "before_score": 5,
        "after_score": 8,
        "before": "Basic XFCE with dark theme",
        "after": "Professional desktop with 200+ apps",
        "added": [
            "XFCE 4.20 desktop",
            "Dark teal theme (Arc-Dark + Papirus)",
            "Custom wallpaper",
            "Welcome page with quick start",
            "LASTxOS Control Center",
            "200+ applications pre-installed",
            "LibreOffice full suite",
            "GIMP, Inkscape, OBS Studio",
            "Firefox, Chromium browsers",
            "Thunderbird email",
            "File manager with archive support",
            "Terminal with tools",
            "Screenshot tool",
            "System monitors",
        ]
    },
    "ai_llm": {
        "name": "AI/LLM Integration",
        "before_score": 3,
        "after_score": 8,
        "before": "Optional Ollama bridge",
        "after": "Full LLM integration with system context",
        "added": [
            "Ollama LLM manager (install/start/configure)",
            "6 recommended models (qwen2.5-coder, llama3.2, etc.)",
            "System context builder (teaches LLM about LASTxOS)",
            "Tool calling (16 tools the LLM can invoke)",
            "Live system state injection (CPU/RAM/kernel/firewall)",
            "Temperature/context length configuration",
            "Model download management",
            "LLM status monitoring",
        ]
    },
    "learning": {
        "name": "Learning System",
        "before_score": 2,
        "after_score": 9,
        "before": "Basic key-value memory",
        "after": "TF-IDF search, pattern mining, behavioral profiling",
        "added": [
            "TF-IDF semantic search",
            "Audit log pattern mining (single actions, bigrams, trigrams)",
            "Behavioral profiling (time-of-day, action frequency)",
            "Automatic skill discovery from patterns",
            "Context-aware memory with importance weighting",
            "Forgetting curve (old memories fade)",
            "Correction learning (remembers right way)",
            "Workflow mining (3-5 step sequences)",
            "Smart knowledge extraction from text",
            "Recommendation engine (time + pattern aware)",
        ]
    },
    "vision": {
        "name": "Screen Vision",
        "before_score": 1,
        "after_score": 7,
        "before": "No screen understanding",
        "after": "OCR, UI detection, screen comparison, window tracking",
        "added": [
            "OCR text extraction (Tesseract)",
            "Text-on-screen search with coordinates",
            "UI element detection (buttons, dialogs, menus)",
            "Color region finding",
            "Active window tracking",
            "Window listing",
            "Screenshot comparison (pixel diff)",
            "Change detection between screenshots",
            "Vision model integration (llava, optional)",
            "Screen resolution detection",
        ]
    },
    "automation": {
        "name": "UI Automation",
        "before_score": 3,
        "after_score": 8,
        "before": "Basic xdotool wrapper",
        "after": "Full autonomous work loop with decision-making",
        "added": [
            "Autonomous work loop (see → think → act → repeat)",
            "LLM-powered task planning",
            "Click at coordinates",
            "Type text with modifier clearing",
            "Key combination pressing",
            "Mouse movement",
            "Application launching",
            "Command execution",
            "Error recovery in loop",
            "Max step limit (prevents infinite loops)",
            "Screen state capture between steps",
        ]
    },
    "browser": {
        "name": "Browser Automation",
        "before_score": 0,
        "after_score": 7,
        "before": "No browser control",
        "after": "Playwright-based full browser control",
        "added": [
            "Navigate to URLs",
            "Click elements by selector/text/coordinates",
            "Type text into forms",
            "Fill form fields",
            "Take browser screenshots",
            "Scrape web content",
            "Multi-tab management",
            "Wait for elements",
            "Page text extraction",
        ]
    },
    "voice": {
        "name": "Voice Control",
        "before_score": 0,
        "after_score": 7,
        "before": "No voice capability",
        "after": "Speech recognition + text-to-speech + authentication",
        "added": [
            "Speech-to-text (Whisper)",
            "Text-to-speech (eSpeak/Piper)",
            "Voice authentication (passphrase)",
            "Voice command loop",
            "Agent callback integration",
            "Voice output for responses",
        ]
    },
    "whatsapp": {
        "name": "WhatsApp Integration",
        "before_score": 0,
        "after_score": 7,
        "before": "No messaging integration",
        "after": "Full WhatsApp bridge with security",
        "added": [
            "WhatsApp Web bridge (Baileys)",
            "QR code pairing",
            "Message receiving and processing",
            "Command execution from WhatsApp",
            "Response sending back",
            "Owner-only access control",
            "Audit logging of all commands",
            "Connection management",
        ]
    },
    "self_update": {
        "name": "Self-Update",
        "before_score": 0,
        "after_score": 8,
        "before": "No update mechanism",
        "after": "GitHub-connected with permission gates and rollback",
        "added": [
            "GitHub release checking",
            "Commit history display",
            "Changelog display",
            "Permission gate (asks before applying)",
            "SHA-256 checksum verification",
            "Automatic backup before update",
            "Rollback capability",
            "Update history logging",
            "Knowledge base refresh",
            "Configurable repository",
        ]
    },
    "recovery": {
        "name": "Recovery & Backup",
        "before_score": 3,
        "after_score": 8,
        "before": "Basic Timeshift mention",
        "after": "Full backup, snapshot, restore, and recovery tools",
        "added": [
            "Timeshift system snapshots",
            "Deja Dup file backups",
            "Manual backup (tar/rsync)",
            "Backup scheduling",
            "Restore from backup",
            "GParted disk management",
            "GNOME Disks",
            "SMART diagnostics",
            "TestDisk file recovery",
            "Live USB recovery",
            "GRUB repair tools",
        ]
    },
    "developer": {
        "name": "Developer Tools",
        "before_score": 4,
        "after_score": 8,
        "before": "Basic build tools",
        "after": "Full development suite",
        "added": [
            "Python 3 + pip + venv",
            "Node.js + npm",
            "Ruby",
            "Go",
            "Rust (via cargo)",
            "Git with GUI tools",
            "Vim editor",
            "tmux terminal multiplexer",
            "build-essential (gcc, g++, make)",
            "CMake",
            "Docker (installable)",
            "VS Code (installable via Flatpak)",
        ]
    },
    "installer": {
        "name": "Installer",
        "before_score": 4,
        "after_score": 7,
        "before": "Basic Calamares reference",
        "after": "Branded Calamares with LASTxOS identity",
        "added": [
            "Calamares graphical installer",
            "LASTxOS branding and theme",
            "Partition management",
            "User account creation",
            "Encryption support",
            "Dual-boot detection",
            "GRUB bootloader setup",
            "Post-install configuration",
        ]
    },
    "knowledge_base": {
        "name": "Knowledge Database",
        "before_score": 2,
        "after_score": 9,
        "before": "No knowledge base",
        "after": "35+ professional entries with semantic search",
        "added": [
            "System administration (10 topics)",
            "Security/penetration testing (8 topics)",
            "Development (4 topics)",
            "Networking (3 topics)",
            "Desktop (2 topics)",
            "Gaming (2 topics)",
            "Agent usage (4 topics)",
            "TF-IDF semantic search",
            "Confidence scoring",
            "Tag-based categorization",
        ]
    },
}

def print_scores():
    print("\n" + "="*65)
    print("  LASTxOS FEATURE SCORES — BEFORE vs AFTER")
    print("="*65)
    print(f"  {'Feature':<25} {'Before':>7} {'After':>7} {'Change':>8}")
    print("  " + "-"*55)
    
    total_before = 0
    total_after = 0
    total_added = 0
    
    for key, f in FEATURES.items():
        change = f["after_score"] - f["before_score"]
        arrow = "↑" if change > 0 else "→"
        print(f"  {f['name']:<25} {f['before_score']:>5}/10 {f['after_score']:>5}/10 {arrow} {change:>+3}")
        total_before += f["before_score"]
        total_after += f["after_score"]
        total_added += len(f["added"])
    
    avg_before = total_before / len(FEATURES)
    avg_after = total_after / len(FEATURES)
    
    print("  " + "="*55)
    print(f"  {'OVERALL':<25} {avg_before:>5.1f}/10 {avg_after:>5.1f}/10 ↑ {avg_after-avg_before:>+3.1f}")
    print(f"\n  Total features: {len(FEATURES)}")
    print(f"  Total improvements: {total_added}")
    print(f"  Overall improvement: {(avg_after/avg_before*100-100):.0f}%")

def print_additions():
    print("\n" + "="*65)
    print("  EVERYTHING ADDED — COMPLETE FEATURE LIST")
    print("="*65)
    
    for key, f in FEATURES.items():
        print(f"\n  {f['name']} ({f['before_score']}→{f['after_score']}/10)")
        print(f"  Before: {f['before']}")
        print(f"  After:  {f['after']}")
        print(f"  Added:")
        for item in f["added"]:
            print(f"    + {item}")

if __name__ == "__main__":
    print_scores()
    print_additions()
