"""
NetScan - Core Scanner Module
Handles all nmap-based scanning operations: port discovery, OS detection, service/version detection.
"""

import nmap
import socket
import ipaddress
from datetime import datetime
from typing import Optional


class ScanResult:
    """Container for scan results from a single host."""

    def __init__(self, host: str):
        self.host = host
        self.hostname = ""
        self.state = "unknown"
        self.os_matches = []
        self.ports = []       # list of dicts with port info
        self.scan_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.latency = ""

    def to_dict(self) -> dict:
        return {
            "host": self.host,
            "hostname": self.hostname,
            "state": self.state,
            "os_matches": self.os_matches,
            "ports": self.ports,
            "scan_time": self.scan_time,
            "latency": self.latency,
        }


class NetScanner:
    """Main scanner class wrapping python-nmap."""

    SCAN_PROFILES = {
        "quick": {
            "args": "-T4 -F",
            "description": "Fast scan of top 100 ports",
        },
        "standard": {
            "args": "-T4 -sV -sC -p-",
            "description": "Full port scan with service/version detection",
        },
        "stealth": {
            "args": "-T2 -sS -sV --max-retries 1",
            "description": "Slow, stealthy SYN scan",
        },
        "os": {
            "args": "-T4 -O -sV",
            "description": "OS detection + service version on common ports",
        },
        "aggressive": {
            "args": "-T4 -A -p-",
            "description": "Aggressive: OS, version, script, traceroute",
        },
        "vuln": {
            "args": "-T4 --script=vuln",
            "description": "Vulnerability scan using NSE scripts",
        },
        "udp": {
            "args": "-sU -T4 --top-ports 100",
            "description": "UDP top-100 ports scan",
        },
    }

    def __init__(self):
        self.nm = nmap.PortScanner()
        self.results: list[ScanResult] = []
        self.scan_meta = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan(
        self,
        target: str,
        profile: str = "standard",
        custom_ports: Optional[str] = None,
        extra_args: str = "",
        os_detection: bool = True,
    ) -> list[ScanResult]:
        """
        Run an nmap scan against *target* using the given profile.

        Args:
            target:       IP, CIDR, hostname or range (e.g. 192.168.1.0/24)
            profile:      One of the keys in SCAN_PROFILES
            custom_ports: Port string passed directly to -p (overrides profile)
            extra_args:   Any additional raw nmap flags
            os_detection: Append -O flag if True and not already in profile args

        Returns list of ScanResult objects.
        """
        profile_cfg = self.SCAN_PROFILES.get(profile, self.SCAN_PROFILES["standard"])
        nmap_args = profile_cfg["args"]

        if custom_ports:
            nmap_args += f" -p {custom_ports}"

        if os_detection and "-O" not in nmap_args and "-A" not in nmap_args:
            nmap_args += " -O"

        if extra_args:
            nmap_args += f" {extra_args}"

        print(f"\n[*] Target   : {target}")
        print(f"[*] Profile  : {profile} – {profile_cfg['description']}")
        print(f"[*] Arguments: {nmap_args}")
        print(f"[*] Started  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        try:
            self.nm.scan(hosts=target, arguments=nmap_args)
        except nmap.PortScannerError as exc:
            print(f"[!] Nmap error: {exc}")
            raise

        self.scan_meta = {
            "command": self.nm.command_line(),
            "nmap_version": self.nm.nmap_version(),
            "scan_start": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "profile": profile,
            "profile_description": profile_cfg["description"],
            "target": target,
        }

        self.results = []
        for host in self.nm.all_hosts():
            result = self._parse_host(host)
            self.results.append(result)
            self._print_host_summary(result)

        print(f"\n[+] Scan complete. {len(self.results)} host(s) processed.")
        return self.results

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse_host(self, host: str) -> ScanResult:
        data = self.nm[host]
        sr = ScanResult(host)

        # Hostname
        hostnames = data.hostnames()
        if hostnames:
            sr.hostname = hostnames[0].get("name", "")

        sr.state = data.state()

        # Latency
        if "status" in data and "reason_ttl" in data["status"]:
            sr.latency = str(data["status"]["reason_ttl"])

        # OS detection
        if "osmatch" in data:
            for match in data["osmatch"]:
                os_entry = {
                    "name": match.get("name", "Unknown"),
                    "accuracy": match.get("accuracy", "0"),
                    "osfamily": "",
                    "osgen": "",
                }
                if "osclass" in match and match["osclass"]:
                    cls = match["osclass"][0]
                    os_entry["osfamily"] = cls.get("osfamily", "")
                    os_entry["osgen"] = cls.get("osgen", "")
                sr.os_matches.append(os_entry)

        # Ports
        for proto in data.all_protocols():
            port_ids = sorted(data[proto].keys())
            for port in port_ids:
                port_data = data[proto][port]
                port_entry = {
                    "port": port,
                    "proto": proto,
                    "state": port_data.get("state", "unknown"),
                    "service": port_data.get("name", ""),
                    "product": port_data.get("product", ""),
                    "version": port_data.get("version", ""),
                    "extrainfo": port_data.get("extrainfo", ""),
                    "cpe": port_data.get("cpe", ""),
                    "script": port_data.get("script", {}),
                }
                sr.ports.append(port_entry)

        return sr

    def _print_host_summary(self, sr: ScanResult):
        state_icon = "✓" if sr.state == "up" else "✗"
        host_display = f"{sr.host}"
        if sr.hostname:
            host_display += f" ({sr.hostname})"

        print(f"  [{state_icon}] {host_display}  —  State: {sr.state.upper()}")

        if sr.os_matches:
            best = sr.os_matches[0]
            print(f"      OS: {best['name']}  (accuracy: {best['accuracy']}%)")

        open_ports = [p for p in sr.ports if p["state"] == "open"]
        if open_ports:
            print(f"      Open ports ({len(open_ports)}):")
            for p in open_ports[:15]:
                svc = p["service"]
                ver = f"{p['product']} {p['version']}".strip()
                ver_str = f"  [{ver}]" if ver else ""
                print(f"        {p['port']}/{p['proto']:<4}  {svc:<18}{ver_str}")
            if len(open_ports) > 15:
                print(f"        ... and {len(open_ports) - 15} more")

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def resolve_host(target: str) -> str:
        """Return resolved IP or the original string."""
        try:
            return socket.gethostbyname(target)
        except socket.gaierror:
            return target

    @staticmethod
    def validate_target(target: str) -> bool:
        """Basic validation: IP, CIDR, or resolvable hostname."""
        try:
            ipaddress.ip_network(target, strict=False)
            return True
        except ValueError:
            pass
        try:
            socket.gethostbyname(target)
            return True
        except socket.gaierror:
            return False
