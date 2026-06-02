"""BCrypt hash / verify helper.

Usage:
  python bcrypt_util.py hash "plaintext" [--rounds 10]
  python bcrypt_util.py verify "plaintext" "$2b$..."
"""
import argparse
import sys

try:
    import bcrypt
except ImportError:
    print("ERROR: bcrypt package not installed. Run: pip install bcrypt", file=sys.stderr)
    sys.exit(2)


def cmd_hash(plaintext: str, rounds: int):
    salt = bcrypt.gensalt(rounds=rounds)
    hashed = bcrypt.hashpw(plaintext.encode("utf-8"), salt)
    print(hashed.decode("utf-8"))


def cmd_verify(plaintext: str, hashed: str):
    ok = bcrypt.checkpw(plaintext.encode("utf-8"), hashed.encode("utf-8"))
    print("true" if ok else "false")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("hash")
    h.add_argument("plaintext")
    h.add_argument("--rounds", type=int, default=10)

    v = sub.add_parser("verify")
    v.add_argument("plaintext")
    v.add_argument("hash")

    args = ap.parse_args()
    if args.cmd == "hash":
        cmd_hash(args.plaintext, args.rounds)
    elif args.cmd == "verify":
        cmd_verify(args.plaintext, args.hash)


if __name__ == "__main__":
    main()
