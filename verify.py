#!/usr/bin/env python3
"""Check hybrid preference, classical compatibility and the HTTPS certificate."""

import argparse
import os
import re
import subprocess
import sys


def check_handshake(hostname, port, label, groups, expected):
    command = [
        "openssl", "s_client", "-brief", "-tls1_3",
        "-connect", f"{hostname}:{port}", "-servername", hostname,
        "-verify_hostname", hostname, "-verify_return_error", "-groups", groups,
    ]
    try:
        result = subprocess.run(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, errors="replace", timeout=15,
            env={**os.environ, "LC_ALL": "C"},
        )
    except subprocess.TimeoutExpired:
        print(f"FAIL  {label}: no handshake completed within 15 seconds", file=sys.stderr)
        return False

    if result.returncode or not re.search(r"^Verification: OK$", result.stdout, re.M):
        print(f"FAIL  {label}: a verified TLS connection was required", file=sys.stderr)
        print(result.stdout.strip(), file=sys.stderr)
        return False

    # OpenSSL reports named groups for hybrid exchanges and a temporary key
    # for some classical exchanges, depending on the version of s_client.
    match = re.search(
        r"^(?:Negotiated TLS1\.3 group|(?:Peer|Server) Temp Key):\s*(\S+?)(?:,|$)",
        result.stdout, re.M,
    )
    selected = match.group(1) if match else "unreported"
    if selected.lower() != expected.lower():
        print(f"FAIL  {label}: expected {expected}, got {selected} (certificate verified)",
              file=sys.stderr)
        return False
    print(f"PASS  {label:<17}  TLS 1.3  {expected:<14}  (certificate verified)")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hostname", help="server DNS name, for example example.com")
    parser.add_argument("--port", type=int, default=443, help="TCP port (default 443)")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-]*", args.hostname):
        parser.error("supply a DNS hostname without a scheme, port or path")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")

    try:
        hybrid = check_handshake(args.hostname, args.port, "Hybrid preferred",
                                 "*X25519MLKEM768:*X25519", "X25519MLKEM768")
        classical = check_handshake(args.hostname, args.port, "Classical client",
                                    "X25519", "X25519")
    except FileNotFoundError:
        parser.exit(2, "OpenSSL 3.5 or later is required on your PATH.\n")
    return 0 if hybrid and classical else 1


if __name__ == "__main__":
    sys.exit(main())
