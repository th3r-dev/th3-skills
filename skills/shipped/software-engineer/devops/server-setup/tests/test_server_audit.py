import io
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import server_audit as sa

S = sa.section
REF = Path(__file__).resolve().parents[1] / "references"

UBUNTU_SSHD_DEFAULT = """port 22
addressfamily any
listenaddress [::]:22
listenaddress 0.0.0.0:22
usepam yes
logingracetime 120
x11displayoffset 10
maxauthtries 6
permitrootlogin without-password
pubkeyauthentication yes
passwordauthentication yes
kbdinteractiveauthentication no
x11forwarding yes
"""

UFW_ACTIVE = """Status: active

To                         Action      From
--                         ------      ----
OpenSSH                    ALLOW       Anywhere
80/tcp                     ALLOW       Anywhere
OpenSSH (v6)               ALLOW       Anywhere (v6)
"""

NFT_FIREWALLD = """table inet firewalld {
\tchain filter_INPUT {
\t\ttype filter hook input priority filter + 10; policy accept;
\t\tct state { established, related } accept
\t\tiifname "lo" accept
\t\tjump filter_INPUT_ZONES
\t\treject with icmpx admin-prohibited
\t}
}
"""

NFT_DOCKER_ONLY = """table ip nat {
\tchain DOCKER {
\t}
\tchain POSTROUTING {
\t\ttype nat hook postrouting priority srcnat; policy accept;
\t\tip saddr 172.17.0.0/16 oifname != "docker0" counter masquerade
\t}
}
table ip filter {
\tchain DOCKER-USER {
\t\tcounter return
\t}
\tchain FORWARD {
\t\ttype filter hook forward priority filter; policy drop;
\t\tcounter jump DOCKER-USER
\t}
}
"""

NFT_HAND_DROP = """table inet filter {
\tchain input {
\t\ttype filter hook input priority filter; policy drop;
\t\tct state established,related accept
\t\ttcp dport 22 accept
\t}
}
"""

SS_REAL = """LISTEN 0      4096   127.0.0.53%lo:53         0.0.0.0:*
LISTEN 0      4096         0.0.0.0:22         0.0.0.0:*
LISTEN 0      4096            [::]:22            [::]:*
LISTEN 0      511                *:8080             *:*
LISTEN 0      4096   0.0.0.0%eth0:9100        0.0.0.0:*
LISTEN 0      128            [::1]:5432           [::]:*
"""


def rules(text, **kw):
    return {r["rule"] for r in sa.audit(sa.parse_bundle(text), **kw)}


def test_selftest():
    sa.selftest()


def test_ubuntu_default_sshd_allows_passwords_but_not_root_password():
    found = rules(S("sshd", 0, UBUNTU_SSHD_DEFAULT))
    assert "ssh-password-auth" in found
    assert "ssh-root-login" not in found


def test_firewall_sources():
    assert "no-firewall" not in rules(S("ufw", 0, UFW_ACTIVE))
    assert "no-firewall" not in rules(S("ufw", 127, "") + S("firewalld", 0, "running") + S("nft", 0, NFT_FIREWALLD))
    assert "no-firewall" not in rules(S("ufw", 127, "") + S("firewalld", 127, "") + S("nft", 0, NFT_HAND_DROP))


def test_runtime_tables_are_not_a_firewall():
    found = rules(S("ufw", 0, "Status: inactive") + S("firewalld", 252, "not running") + S("nft", 0, NFT_DOCKER_ONLY))
    assert "no-firewall" in found


def test_unreadable_firewall_is_unknown_and_exit_2():
    rows = sa.audit(sa.parse_bundle(S("sshd", 0, "passwordauthentication no\npermitrootlogin no")
                                    + S("ufw", 1, "sudo: a password is required")
                                    + S("firewalld", 127, "") + S("nft", 1, "sudo: a password is required")))
    assert "firewall-unreadable" in {r["rule"] for r in rows}
    assert sa.exit_code(rows) == 2


def test_high_beats_unknown_for_exit_code():
    rows = sa.audit(sa.parse_bundle(S("sshd", 0, "passwordauthentication yes") + S("ufw", 1, "denied")))
    assert sa.exit_code(rows) == 1


def test_listener_parse_handles_ipv6_star_and_iface():
    ports = sorted(m.split()[1] for m in (r["message"] for r in sa.audit(sa.parse_bundle(S("ss", 0, SS_REAL)))
                                          if r["rule"] == "port-exposed"))
    assert ports == ["8080", "9100"], ports


def test_rhel_auto_updates_and_reboot():
    found = rules(S("dnf_automatic", 3, "active\ninactive\ninactive") + S("reboot_rpm", 1, "Reboot is required"))
    assert "auto-updates-off" not in found
    assert "reboot-pending" in found
    download_only = S("dnf_automatic", 3, "inactive\ninactive\nactive") + S("dnf_conf", 0, "[commands]\napply_updates = no")
    assert "auto-updates-off" in rules(download_only)
    dnf5_on = S("dnf_automatic", 3, "inactive\ninactive\nactive") + S("dnf_conf", 0, "[commands]\napply_updates = yes")
    assert "auto-updates-off" not in rules(dnf5_on)
    assert "auto-updates-off" in rules(S("apt_periodic", 0, 'APT::Periodic::Unattended-Upgrade "1";') + S("apt_uu_pkg", 1, ""))


def test_collector_only_runs_allowlisted_read_only_commands():
    script = sa.collector_script()
    runs = [shlex.split(line)[1:] for line in script.splitlines() if line.startswith("run ")]
    assert [(r[0], r[1] == "1", r[2:]) for r in runs] == sa.ALLOWLIST
    write_words = {"rm", "mv", "cp", "tee", "dd", "chmod", "chown", "enable", "disable", "start", "stop", "restart",
                   "reload", "install", "upgrade", "set-ntp", "add", "delete", "flush", "--permanent", "--force"}
    for name, _, argv in sa.ALLOWLIST:
        assert not set(argv) & write_words, argv
        assert not any(">" in a for a in argv), argv
        if argv[0] == "systemctl":
            assert argv[1] == "is-active", argv
    body = script.split("}\n", 1)[0]
    assert not re.search(r">(?!/dev/null|&1)", body.replace("2>&1", "")), body


def test_main_reads_stdin_and_json(capsys):
    assert sa.main(["-", "--json"], io.StringIO(sa.SELFTEST_GOOD)) == 0
    assert capsys.readouterr().out.strip() == "[]"


def test_cloud_init_template_sets_the_baseline():
    text = (REF / "cloud-init.yaml").read_text()
    assert text.startswith("#cloud-config\n")
    for needle in ("ssh_pwauth: false", "disable_root: true", "lock_passwd: true", "ssh_authorized_keys:",
                   "package_update: true", "package_upgrade: true", "- ufw", "- fail2ban", "- unattended-upgrades",
                   "PasswordAuthentication no", "PermitRootLogin no", 'APT::Periodic::Unattended-Upgrade "1";',
                   "[ufw, --force, enable]", "[sshd, -t]"):
        assert needle in text, needle
    assert "passwd:" not in text.replace("lock_passwd:", "")


def test_no_sudo_is_unknown_not_absent():
    bundle = S("sshd", 126, "sudo: not available, cannot run as root") + S("ufw", 126, "sudo: not available")
    bundle += S("firewalld", 127, "") + S("nft", 126, "sudo: not available")
    rows = sa.audit(sa.parse_bundle(bundle))
    found = {r["rule"] for r in rows}
    assert {"ssh-unreadable", "firewall-unreadable"} <= found, found
    assert not found & {"no-firewall", "no-sshd"}, found
    assert sa.exit_code(rows) == 2


def test_time_falls_back_to_the_service_when_dbus_is_missing():
    no_bus = S("timesync", 1, "Failed to connect to bus: No such file or directory")
    assert "time-sync-off" not in rules(no_bus + S("timesvc", 3, "active\ninactive\ninactive"))
    assert "time-sync-off" in rules(no_bus + S("timesvc", 3, "inactive\ninactive\ninactive"))
    assert "time-unreadable" in rules(no_bus)


def test_unknown_quotes_the_real_error():
    rows = sa.audit(sa.parse_bundle(S("sshd", 255, "Missing privilege separation directory: /run/sshd")))
    msg = next(r["message"] for r in rows if r["rule"] == "ssh-unreadable")
    assert "/run/sshd" in msg
