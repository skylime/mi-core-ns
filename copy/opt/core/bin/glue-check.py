#!/usr/bin/env python
import argparse, socket, subprocess, sys


def dig(*args, timeout=10):
    try:
        res = subprocess.run(
            ["dig", "+time=3", *args],
            capture_output=True, text=True, check=True, timeout=timeout,
        )
    except Exception as e:
        raise RuntimeError(f"dig failed ({e}): {' '.join(args)}") from e

    lines = [l for l in res.stdout.splitlines() if l and not l.startswith(";")]
    notes = [l.lstrip(";; ") for l in res.stdout.splitlines() if l.startswith(";;")]
    if not lines and notes:
        raise RuntimeError(notes[0])
    return lines


def parse_args():
    p = argparse.ArgumentParser(description="Check DNS glue record")
    p.add_argument("-n", "--ns", default=socket.gethostname(), help="Nameserver to check")
    p.add_argument("-t", "--timeout", type=float, default=10)
    return p.parse_args()


def main(args):
    ns = args.ns.rstrip(".")
    zone = ns.partition(".")[2].rstrip(".")
    if not zone:
        raise RuntimeError(f"Could not find zone for '{ns}'.")

    parent_zone = zone.partition(".")[2]
    if not parent_zone:
        raise RuntimeError(f"Could not find parent zone for '{zone}'")

    parents = dig("+short", f"{parent_zone}.", "NS", timeout=args.timeout)
    if not parents:
        raise RuntimeError(f"No NS records for '{parent_zone}'")
    parent = parents[0].rstrip(".")

    glue_lines = dig("+norecurse", f"@{parent}", zone, "NS", timeout=args.timeout)
    glue = sorted(
        p[4]
        for line in glue_lines
        if len(p := line.split()) >= 5 and p[0] == f"{ns}." and p[3] in ("A", "AAAA")
    )
    if not glue:
        raise RuntimeError(f"No glue records for '{ns}' on '{parent}'")

    actual = sorted(
        dig("+short", ns, "A", ns, "AAAA", timeout=args.timeout)
    )
    if not actual:
        raise RuntimeError(f"No A/AAAA records for '{ns}'")

    if glue != actual:
        print("Glue-Record mismatch!")
        print(f" Glue:     {glue}")
        print(f" Expected: {actual}")
        return 1
    return 0


if __name__ == "__main__":
    try:
        args = parse_args()
        sys.exit(main(args))
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(2)
