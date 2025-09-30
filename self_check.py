#!/usr/bin/env python3
import shutil
import subprocess
import sys
from typing import List, Tuple

TOOLS: List[Tuple[str, List[str]]] = [
    ("hydra", ["hydra", "-h"]),
    ("nmap", ["nmap", "-V"]),
    ("sqlmap", ["sqlmap", "--version"]),
    ("nikto", ["nikto", "-Version"]),
    ("wpscan", ["wpscan", "--version"]),
    ("dirb", ["dirb", "-h"]),
    ("searchsploit", ["searchsploit", "-v"]),
    ("msfconsole", ["msfconsole", "-v"]),
    ("msfvenom", ["msfvenom", "-h"]),
    ("gobuster", ["gobuster", "version"]),
    ("john", ["john", "--list=build-info"]),
    ("hashcat", ["hashcat", "--version"]),
    ("tshark", ["tshark", "-v"]),
    ("aircrack-ng", ["aircrack-ng", "-h"]),
    ("airodump-ng", ["airodump-ng", "-h"]),
    ("aireplay-ng", ["aireplay-ng", "-h"]),
    ("theHarvester", ["theHarvester", "-h"]),
    ("sherlock", ["sherlock", "-h"]),
    ("nc", ["nc", "-h"]),
    ("hping3", ["hping3", "-v"]),
    ("whatweb", ["whatweb", "--version"]),
    ("ffuf", ["ffuf", "-h"]),
    ("enum4linux", ["enum4linux", "-h"]),
    ("dnsrecon", ["dnsrecon", "-h"]),
    ("fierce", ["fierce", "-h"]),
    ("sublist3r", ["sublist3r", "-h"]),
]

def main() -> int:
    ok = []
    warn = []
    missing = []

    for name, cmd in TOOLS:
        binary = cmd[0]
        if shutil.which(binary) is None:
            missing.append(name)
            continue
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if proc.returncode == 0:
                ok.append(name)
            else:
                # Non-zero may still be fine for some -h commands; mark as warn
                warn.append((name, proc.returncode))
        except Exception as e:
            warn.append((name, str(e)))

    print("ikaliMCP Self-Check Results")
    print("===========================")
    print(f"OK: {len(ok)}")
    if ok:
        print("  " + ", ".join(sorted(ok)))
    print(f"Warnings: {len(warn)}")
    for item in warn:
        print(f"  {item[0]} (exit={item[1]})")
    print(f"Missing: {len(missing)}")
    if missing:
        print("  " + ", ".join(sorted(missing)))

    # Return non-zero only if critical tools missing
    return 1 if missing else 0

if __name__ == "__main__":
    sys.exit(main())

