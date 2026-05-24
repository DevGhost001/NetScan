#!/usr/bin/env python3
"""
NetScan - CLI Entrypoint
Usage: python main.py [options] <target>
"""

import argparse
import sys
import os
from datetime import datetime

from scanner import NetScanner
from report import HTMLReportGenerator


# ─────────────────────────────────────────────────────────────
# Banner
# ─────────────────────────────────────────────────────────────

BANNER = r"""
 _   _      _   ____
| \ | | ___| |_/ ___|  ___ __ _ _ __
|  \| |/ _ \ __\___ \ / __/ _` | '_ \
| |\  |  __/ |_ ___) | (_| (_| | | | |
|_| \_|\___|\__|____/ \___\__,_|_| |_|

  Network Mapping & Intelligence Tool
  Powered by Nmap | github.com/nmap/nmap
"""


# ─────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netscan",
        description="NetScan – Python network mapping tool with Nmap integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Profiles:
  quick      Fast scan of top 100 ports  (-T4 -F)
  standard   Full port scan + service/version detection  (default)
  stealth    Slow, stealthy SYN scan  (-T2 -sS)
  os         OS detection + service version  (-T4 -O -sV)
  aggressive OS, version, scripts, traceroute  (-T4 -A)
  vuln       Vulnerability scan via NSE scripts
  udp        UDP top-100 ports

Examples:
  python main.py 192.168.1.1
  python main.py 192.168.1.0/24 -p os -o reports/lan_scan.html
  python main.py scanme.nmap.org -p aggressive --ports 22,80,443
  python main.py 10.0.0.1 -p quick --no-os --extra-args "--max-retries 2"
""",
    )

    parser.add_argument(
        "target",
        help="Target: IP address, CIDR range, hostname, or nmap-compatible range",
    )
    parser.add_argument(
        "-p", "--profile",
        default="standard",
        choices=list(NetScanner.SCAN_PROFILES.keys()),
        metavar="PROFILE",
        help="Scan profile (default: standard). See Profiles section below.",
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        metavar="FILE",
        help="Output HTML report path (default: reports/<target>_<timestamp>.html)",
    )
    parser.add_argument(
        "--ports",
        default=None,
        metavar="PORTS",
        help="Custom port specification, e.g. '22,80,443' or '1-1024'",
    )
    parser.add_argument(
        "--no-os",
        action="store_true",
        help="Disable OS detection (faster, requires fewer privileges)",
    )
    parser.add_argument(
        "--extra-args",
        default="",
        metavar="ARGS",
        help="Extra raw nmap arguments (quote them: --extra-args '-Pn --script http-headers')",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Skip HTML report generation (console output only)",
    )
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="Open the HTML report in the default browser after generation",
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="List all available scan profiles and exit",
    )
    return parser


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def list_profiles():
    print("\n  Available scan profiles:\n")
    for name, cfg in NetScanner.SCAN_PROFILES.items():
        print(f"  {'%-12s' % name}  {cfg['description']}")
        print(f"  {' '*12}  Args: {cfg['args']}\n")


def default_output_path(target: str) -> str:
    safe_target = target.replace("/", "_").replace(":", "-").replace(" ", "_")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join("reports", f"{safe_target}_{ts}.html")


def check_root():
    """Warn if OS detection requires root."""
    if os.name != "nt" and os.geteuid() != 0:
        print(
            "[!] WARNING: OS detection (-O) requires root/administrator privileges.\n"
            "    Run with 'sudo python main.py ...' or use --no-os to suppress this.\n"
        )


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────

def main():
    print(BANNER)

    parser = build_parser()
    args = parser.parse_args()

    if args.list_profiles:
        list_profiles()
        sys.exit(0)

    # Validate target
    scanner = NetScanner()
    if not scanner.validate_target(args.target):
        print(f"[!] Invalid or unresolvable target: {args.target}")
        sys.exit(1)

    # Root warning for OS detection
    if not args.no_os and "-O" in NetScanner.SCAN_PROFILES.get(args.profile, {}).get("args", "") or not args.no_os:
        check_root()

    # Run scan
    try:
        results = scanner.scan(
            target=args.target,
            profile=args.profile,
            custom_ports=args.ports,
            extra_args=args.extra_args,
            os_detection=not args.no_os,
        )
    except PermissionError:
        print("\n[!] Permission denied. Try running with sudo.")
        sys.exit(1)
    except Exception as exc:
        print(f"\n[!] Scan failed: {exc}")
        sys.exit(1)

    if not results:
        print("[!] No hosts returned from scan.")
        if args.no_report:
            sys.exit(0)

    # Generate report
    if not args.no_report:
        output_path = args.output or default_output_path(args.target)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        print(f"\n[*] Generating HTML report…")
        gen = HTMLReportGenerator(results, scanner.scan_meta)
        saved = gen.save(output_path)
        print(f"[+] Report saved → {os.path.abspath(saved)}")

        if args.open_browser:
            import webbrowser
            webbrowser.open(f"file://{os.path.abspath(saved)}")
            print("[+] Opened in default browser.")


if __name__ == "__main__":
    main()
