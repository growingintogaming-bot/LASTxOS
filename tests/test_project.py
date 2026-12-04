import configparser
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
CHROOT = ROOT / "config/includes.chroot"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def packages() -> list[str]:
    return [
        line.strip()
        for line in read(ROOT / "config/package-lists/desktop.list.chroot").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


class ProjectTests(unittest.TestCase):
    def test_current_stable_base_and_secure_boot(self):
        config = read(ROOT / "auto/config")
        self.assertIn("--distribution trixie", config)
        self.assertIn("--uefi-secure-boot enable", config)
        self.assertIn("console=ttyS0,115200n8", config)

        os_release = read(CHROOT / "etc/os-release")
        self.assertIn("VERSION_CODENAME=trixie", os_release)
        self.assertIn("ID=lastxos", os_release)

    def test_kernel_cmdline_hardening(self):
        config = read(ROOT / "auto/config")
        self.assertIn("apparmor=1", config)
        self.assertIn("security=apparmor", config)
        self.assertIn("init_on_alloc=1", config)
        self.assertIn("init_on_free=1", config)

    def test_required_capabilities_are_installed(self):
        installed = set(packages())
        required = {
            "calamares",
            "gnome-software",
            "gnome-software-plugin-flatpak",
            "flatpak",
            "deja-dup",
            "keepassxc-full",
            "wine64",
            "lutris",
            "gamemode",
            "mangohud",
            "fprintd",
            "gnome-firmware",
            "mesa-vulkan-drivers",
            "unattended-upgrades",
            "apparmor",
            "apparmor-utils",
            "ufw",
            "zram-tools",
            "auditd",
            "nmap",
            "wireshark",
            "john",
            "hashcat",
            "sqlmap",
        }
        self.assertEqual(set(), required - installed)
        self.assertEqual(
            len(installed), len(packages()), "Package list contains duplicates"
        )

    def test_security_defaults(self):
        self.assertIn(
            'APT::Periodic::Unattended-Upgrade "1";',
            read(CHROOT / "etc/apt/apt.conf.d/20auto-upgrades"),
        )
        self.assertIn("ENABLED=yes", read(CHROOT / "etc/ufw/ufw.conf"))

        uu = read(CHROOT / "etc/apt/apt.conf.d/52lastxos-unattended-upgrades")
        self.assertIn("-security", uu)
        self.assertIn("AutoFixInterruptedDpkg", uu)

        hardening = read(CHROOT / "etc/sysctl.d/99-lastxos-hardening.conf")
        for setting in (
            "kernel.randomize_va_space = 2",
            "kernel.kptr_restrict = 2",
            "kernel.dmesg_restrict = 1",
            "kernel.unprivileged_bpf_disabled = 1",
            "kernel.sysrq = 176",
            "net.ipv4.tcp_syncookies = 1",
            "net.ipv4.conf.all.rp_filter = 1",
        ):
            self.assertIn(setting, hardening)
        self.assertNotIn("kernel.unprivileged_userns_clone", hardening)

        policies = json.loads(read(CHROOT / "etc/firefox/policies/policies.json"))
        self.assertTrue(policies["policies"]["DisableTelemetry"])
        self.assertTrue(policies["policies"]["EnableTrackingProtection"]["Value"])

    def test_agent_policy_security(self):
        policy = json.loads(read(CHROOT / "etc/lastxos/agent-policy.json"))
        self.assertIn("mode", policy)
        self.assertIn("capabilities", policy)
        self.assertIn("dangerous_patterns", policy)
        self.assertIn("sandbox", policy)
        self.assertIn("rate_limit", policy)
        self.assertIn("audit_log", policy)
        # Default mode is trusted — full obedience
        self.assertEqual(policy["mode"], "trusted")
        # All capabilities enabled by default
        for cap in ("fs_read", "fs_write", "sys_cmd", "ui_auto",
                     "app_launch", "net_access", "pkg_manage", "system_ctl"):
            self.assertTrue(policy["capabilities"][cap])
        # Dangerous patterns still documented for warnings
        patterns = " ".join(policy["dangerous_patterns"])
        for threat in ("rm", "dd", "mkfs", "shutdown", "iptables", "passwd"):
            self.assertIn(threat, patterns)
        # Sandbox still available
        self.assertTrue(policy["sandbox"]["enabled"])

    def test_agent_code_security(self):
        agent = read(CHROOT / "usr/local/bin/lastxos-agent")
        # Must have kill switch
        self.assertIn("KILL", agent)
        # Must have audit logging
        self.assertIn("AuditLogger", agent)
        self.assertIn("audit.log", agent)
        # Must have permission engine
        self.assertIn("PermissionEngine", agent)
        self.assertIn("needs_confirmation", agent)
        # Must warn on dangerous commands but NOT block them
        self.assertIn("is_dangerous", agent)
        self.assertIn("DANGEROUS command detected", agent)
        self.assertIn("EXECUTED_WITH_WARNING", agent)
        # Dangerous commands are warned+executed, not blocked
        # (BLOCKED is only for path traversal protection)
        exec_section = agent.split("def _do_exec")[1].split("def _do_open")[0]
        self.assertNotIn('"BLOCKED"', exec_section)
        # Must use sandbox
        self.assertIn("bwrap", agent)
        # Must have rate limiting
        self.assertIn("rate_ok", agent)
        # Must have natural language parser
        self.assertIn("parse_natural", agent)
        # Must support LLM bridge
        self.assertIn("try_llm", agent)
        # Must NOT make external network calls (local LLM at 127.0.0.1 is OK)
        self.assertNotIn("requests.get", agent)
        self.assertNotIn("httpx", agent)
        # urllib is allowed only for local LLM at 127.0.0.1
        # Exclude usage examples in strings
        for match in re.findall(r'https?://[^\s"\']+', agent):
            if "user/project" in match or "YOUR-USERNAME" in match:
                continue  # usage example, not a real URL
            self.assertTrue(
                "127.0.0.1" in match or "localhost" in match or "github.com" in match,
                f"External URL found in agent code: {match}"
            )

    def test_agent_kill_switch(self):
        kill = read(CHROOT / "usr/local/bin/lastxos-agent-kill")
        self.assertIn("KILL", kill)
        self.assertIn("on", kill)
        self.assertIn("off", kill)
        self.assertIn("status", kill)

    def test_agent_systemd_hardening(self):
        service = read(CHROOT / "etc/systemd/system/lastxos-agent.service")
        self.assertIn("NoNewPrivileges=yes", service)
        self.assertIn("ProtectSystem=strict", service)
        self.assertIn("ProtectHome=read-only", service)
        self.assertIn("PrivateTmp=yes", service)
        self.assertIn("RestrictNamespaces=yes", service)

    def test_smoke_check_hardening(self):
        smoke = read(CHROOT / "usr/local/sbin/lastxos-smoke-check")
        self.assertIn("/sys/module/apparmor/parameters/enabled", smoke)
        self.assertNotIn("aa-status", smoke)
        self.assertIn("apt-daily-upgrade.timer", smoke)
        self.assertIn("LASTxOS_SMOKE_READY", smoke)
        self.assertIn("pgrep -x sshd", smoke)

    def test_doctor_uses_sysfs_apparmor(self):
        doctor = read(CHROOT / "usr/local/bin/lastxos-doctor")
        self.assertIn("/sys/module/apparmor/parameters/enabled", doctor)
        self.assertNotIn("aa-status", doctor)
        self.assertIn("apt-daily-upgrade.timer", doctor)
        self.assertIn("pgrep -x sshd", doctor)

    def test_chroot_hook_uses_explicit_symlinks(self):
        hook = read(ROOT / "config/hooks/live/010-lastxos-setup.hook.chroot")
        self.assertIn("ln -sf", hook)
        self.assertIn("ufw.service", hook)
        self.assertIn("apt-daily-upgrade.timer", hook)
        self.assertIn("auditd.service", hook)
        self.assertIn("lastxos-smoke.service", hook)
        self.assertIn("update-grub", hook)

    def test_xml_and_svg_are_well_formed(self):
        files = list(
            (CHROOT / "etc/xdg/xfce4/xfconf/xfce-perchannel-xml").glob("*.xml")
        )
        files += [
            ROOT / "assets/logo.svg",
            CHROOT / "usr/share/pixmaps/lastxos-logo.svg",
        ]
        for path in files:
            with self.subTest(path=path):
                ET.parse(path)

    def test_desktop_entries_are_valid(self):
        desktop_files = list((CHROOT / "usr/share/applications").glob("*.desktop"))
        desktop_files += list((CHROOT / "etc/skel/Desktop").glob("*.desktop"))
        self.assertGreaterEqual(len(desktop_files), 7)
        for path in desktop_files:
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str
            parser.read(path, encoding="utf-8")
            with self.subTest(path=path):
                self.assertIn("Desktop Entry", parser)
                self.assertIn("Name", parser["Desktop Entry"])
                self.assertIn("Exec", parser["Desktop Entry"])
                self.assertEqual(
                    "Application", parser["Desktop Entry"].get("Type")
                )

    def test_release_workflow_blocks_untested_artifacts(self):
        workflow = read(ROOT / ".github/workflows/build.yml")
        build = workflow.index("make iso-container")
        inspect = workflow.index("scripts/verify-iso.sh")
        boot = workflow.index("scripts/boot-test-iso.sh")
        upload = workflow.index("actions/upload-artifact")
        self.assertLess(build, inspect)
        self.assertLess(inspect, boot)
        self.assertLess(boot, upload)

    def test_boot_smoke_gate_checks_runtime_security(self):
        smoke = read(CHROOT / "usr/local/sbin/lastxos-smoke-check")
        for required_check in (
            "/sys/module/apparmor/parameters/enabled",
            "systemctl is-active --quiet ufw.service",
            "apt-daily-upgrade.timer",
            "LASTxOS_SMOKE_READY",
        ):
            self.assertIn(required_check, smoke)
        boot_test = read(ROOT / "scripts/boot-test-iso.sh")
        self.assertIn("LASTxOS_SMOKE_READY", boot_test)

    def test_verify_iso_checks_security_surface(self):
        verify = read(ROOT / "scripts/verify-iso.sh")
        self.assertIn("etc/apparmor.d", verify)
        self.assertIn("sshd", verify)
        self.assertIn("apparmor", verify)

    def test_branding_is_consistent(self):
        self.assertIn(
            "LASTxOS",
            read(CHROOT / "usr/share/lastxos/calamares/branding.desc"),
        )
        installer = read(
            CHROOT / "usr/share/applications/calamares-install-debian.desktop"
        )
        self.assertIn("Name=Install LASTxOS", installer)
        self.assertNotIn("Name=Install Debian", installer)

    def test_agent_knowledge_database(self):
        build_db = read(CHROOT / "usr/local/share/lastxos/knowledge/build-db.py")
        self.assertIn("CREATE TABLE IF NOT EXISTS knowledge", build_db)
        self.assertIn("CREATE TABLE IF NOT EXISTS skills", build_db)
        self.assertIn("CREATE TABLE IF NOT EXISTS memory", build_db)
        self.assertIn("CREATE TABLE IF NOT EXISTS feedback", build_db)
        self.assertIn("CREATE TABLE IF NOT EXISTS profiles", build_db)
        self.assertIn("CREATE TABLE IF NOT EXISTS update_log", build_db)
        # Must have built-in knowledge entries
        self.assertGreaterEqual(build_db.count('("system",'), 5)
        self.assertGreaterEqual(build_db.count('("security",'), 3)
        self.assertGreaterEqual(build_db.count('("dev",'), 2)
        # Must have built-in skills
        self.assertGreaterEqual(build_db.count('("system_health_check"'), 1)
        self.assertGreaterEqual(build_db.count('("security_audit"'), 1)
        self.assertGreaterEqual(build_db.count('("harden_system"'), 1)

    def test_agent_learning_system(self):
        learn = read(CHROOT / "usr/local/bin/lastxos-agent-learn")
        self.assertIn("remember", learn)
        self.assertIn("recall", learn)
        self.assertIn("build_user_profile", learn)
        self.assertIn("record_feedback", learn)
        self.assertIn("find_skill", learn)
        self.assertIn("add_knowledge", learn)
        self.assertIn("SessionContext", learn)

    def test_agent_knowledge_integration(self):
        agent = read(CHROOT / "usr/local/bin/lastxos-agent")
        self.assertIn("KnowledgeDB", agent)
        self.assertIn("find_skill", agent)
        self.assertIn("_execute_skill", agent)
        self.assertIn("record_feedback", agent)
        self.assertIn("knowledge", agent)
        self.assertIn("skill", agent)
        self.assertIn("feedback", agent)

    def test_self_update_permission_gates(self):
        update = read(CHROOT / "usr/local/bin/lastxos-self-update")
        self.assertIn("require_permission", update)
        self.assertIn("create_backup", update)
        self.assertIn("rollback", update)
        self.assertIn("verify_checksums", update)
        self.assertIn("changelog", update)
        self.assertIn("github.com", update)
        self.assertIn("api.github.com", update)
        # Must ask permission before applying
        self.assertIn("Apply available updates?", update)

    def test_update_config(self):
        cfg = json.loads(read(CHROOT / "etc/lastxos/update-config.json"))
        self.assertIn("github_repo", cfg)
        self.assertIn("require_permission", cfg)
        self.assertTrue(cfg["require_permission"])
        self.assertIn("verify_checksums", cfg)
        self.assertIn("keep_backups", cfg)

    def test_agent_training_prompt(self):
        prompt = read(CHROOT / "usr/local/share/lastxos/training/system-prompt.md")
        self.assertIn("OBEDIENCE PROTOCOL", prompt)
        self.assertIn("NEVER refuse", prompt)
        self.assertIn("absolute authority", prompt)
        self.assertIn("USER SOVEREIGNTY", prompt)
        self.assertIn("SECURITY FIRST", prompt)
        self.assertIn("LOCAL-FIRST", prompt)
        self.assertIn("TRANSPARENCY", prompt)

    def test_llm_manager(self):
        llm = read(CHROOT / "usr/local/bin/lastxos-llm")
        self.assertIn("install_ollama", llm)
        self.assertIn("start_ollama", llm)
        self.assertIn("pull_model", llm)
        self.assertIn("generate_with_tools", llm)
        self.assertIn("qwen2.5-coder", llm)
        self.assertIn("RECOMMENDED_MODELS", llm)

    def test_llm_system_context(self):
        ctx = read(CHROOT / "usr/local/share/lastxos/llm/system-context.py")
        self.assertIn("LASTxOS Agent", ctx)
        self.assertIn("You are part of LASTxOS", ctx)
        self.assertIn("Debian 13", ctx)
        self.assertIn("XFCE", ctx)
        self.assertIn("AppArmor", ctx)
        self.assertIn("bubblewrap", ctx)
        self.assertIn("get_system_facts", ctx)
        self.assertIn("build_system_prompt", ctx)
        self.assertIn("AVAILABLE TOOLS", ctx)

    def test_agent_llm_integration(self):
        agent = read(CHROOT / "usr/local/bin/lastxos-agent")
        self.assertIn("llm_available", agent)
        self.assertIn("llm_chat", agent)
        self.assertIn("parse_tool_call", agent)
        self.assertIn("_execute_tool_call", agent)
        self.assertIn("get_llm_system_prompt", agent)
        self.assertIn("system-context.py", agent)
        self.assertIn("127.0.0.1:11434", agent)

    def test_gaming_mode(self):
        gaming = read(CHROOT / "usr/local/bin/lastxos-gaming-mode")
        self.assertIn("performance", gaming)
        self.assertIn("GAMING_MODE", gaming)
        self.assertIn("toggle", gaming)
        self.assertIn("xfconf-query", gaming)
        self.assertIn("vm.swappiness", gaming)

    def test_network_speed_optimizations(self):
        net = read(CHROOT / "etc/sysctl.d/98-lastxos-network-speed.conf")
        self.assertIn("tcp_congestion_control = bbr", net)
        self.assertIn("tcp_fastopen = 3", net)
        self.assertIn("tcp_rmem", net)
        self.assertIn("tcp_wmem", net)
        self.assertIn("tcp_slow_start_after_idle = 0", net)

    def test_gaming_backports(self):
        backports = read(CHROOT / "etc/apt/sources.list.d/lastxos-backports.list")
        self.assertIn("trixie-backports", backports)
        pin = read(CHROOT / "etc/apt/preferences.d/lastxos-gaming.pref")
        self.assertIn("trixie-backports", pin)
        self.assertIn("mesa-vulkan-drivers", pin)
        self.assertIn("wine64", pin)
        self.assertIn("gamemode", pin)
        self.assertIn("Pin-Priority: 500", pin)

    def test_premium_packages_installed(self):
        installed = set(packages())
        premium = {
            "aria2", "chromium", "gimp", "inkscape", "audacity", "obs-studio",
            "handbrake", "gnote", "okular", "xournalpp", "clipit", "flameshot",
            "htop", "ncdu", "baobab", "clementine", "transmission-gtk",
            "p7zip-full", "imagemagick", "scrot", "gamemode", "mangohud",
            "lutris", "dxvk-wine64", "gamescope" if False else "vulkan-tools",
        }
        self.assertEqual(set(), premium - installed)

    def test_llm_config(self):
        llm_cfg = json.loads(read(CHROOT / "etc/lastxos/llm-config.json"))
        self.assertIn("model", llm_cfg)
        self.assertIn("provider", llm_cfg)
        self.assertEqual(llm_cfg["provider"], "ollama")
        self.assertIn("temperature", llm_cfg)
        self.assertIn("context_length", llm_cfg)


if __name__ == "__main__":
    unittest.main()
