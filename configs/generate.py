"""Render VPCS startup files from the monitored host inventory, offline."""
import argparse
import csv
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import re


def render(inventory):
    lan = IPv4Network("192.168.10.0/24")
    gateway = IPv4Address("192.168.10.254")
    seen = {gateway, lan.network_address, lan.broadcast_address}
    files = {}
    for row in inventory:
        name = row["name"]
        if row["role"] == "router":
            continue
        ip = IPv4Address(row["ip"])
        if not re.fullmatch(r"VPC[1-9][0-9]*", name) or name in files:
            raise ValueError(f"Invalid or duplicate VPCS name: {name}")
        if ip not in lan or ip in seen:
            raise ValueError(f"Invalid or duplicate station address: {ip}")
        seen.add(ip)
        files[name] = f"ip {ip}/{lan.prefixlen} {gateway}\nsave\nping 192.168.20.10\n"
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory for generated files")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    with (root / "hosts.csv").open(encoding="utf-8") as source:
        configs = render(csv.DictReader(source))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    for name, config in configs.items():
        if args.out:
            (args.out / (name + ".txt")).write_text(config, encoding="utf-8")
        elif (root / (name + ".txt")).read_text(encoding="utf-8").strip() != config.strip():
            raise SystemExit(f"Configuration drift: {name}")
    print(f"{len(configs)} VPCS configurations {'generated' if args.out else 'verified'}")

