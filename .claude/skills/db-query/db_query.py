"""Read-only MySQL query helper. Refuses any write operations.

Usage:
  python db_query.py query --sql "SELECT ..." --out path/to/report.md
  python db_query.py script --sql "INSERT ..." --out path/to/script.md
"""
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import pymysql
except ImportError:
    print("ERROR: pymysql not installed. Run: pip install pymysql", file=sys.stderr)
    sys.exit(2)

CREDENTIALS_PATH = Path(".sdd/db-credentials.md")

ALLOWED_PREFIXES = ("SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN", "WITH")
FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|TRUNCATE|DROP|ALTER|CREATE|REPLACE|GRANT|REVOKE|RENAME|CALL)\b",
    re.IGNORECASE,
)


def load_credentials():
    if not CREDENTIALS_PATH.exists():
        print(
            f"ERROR: {CREDENTIALS_PATH} not found. Coordinator should prompt user to create it.",
            file=sys.stderr,
        )
        sys.exit(3)
    cfg = {}
    in_yaml = False
    for line in CREDENTIALS_PATH.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("```yaml"):
            in_yaml = True
            continue
        if s.startswith("```"):
            in_yaml = False
            continue
        if in_yaml and ":" in s:
            k, _, v = s.partition(":")
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    required = ("host", "port", "user", "password", "database")
    missing = [k for k in required if k not in cfg]
    if missing:
        print(f"ERROR: missing keys in db-credentials.md: {missing}", file=sys.stderr)
        sys.exit(3)
    cfg["port"] = int(cfg["port"])
    cfg.setdefault("charset", "utf8mb4")
    return cfg


def is_read_only(sql: str) -> bool:
    cleaned = re.sub(r"--.*$", "", sql, flags=re.MULTILINE)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)
    stmts = [s.strip() for s in cleaned.split(";") if s.strip()]
    for stmt in stmts:
        head = stmt.split(None, 1)[0].upper() if stmt else ""
        if head not in ALLOWED_PREFIXES:
            return False
        if FORBIDDEN_KEYWORDS.search(stmt):
            return False
    return True


def cmd_query(sql: str, out: str):
    if not is_read_only(sql):
        print("REFUSED: write operation detected. Use 'script' mode instead.", file=sys.stderr)
        sys.exit(4)
    cfg = load_credentials()
    conn = pymysql.connect(
        host=cfg["host"], port=cfg["port"], user=cfg["user"],
        password=cfg["password"], database=cfg["database"], charset=cfg["charset"],
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    finally:
        conn.close()

    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# DB 查询快照", "",
        f"**时间**：{ts}", "",
        "**SQL**：", "```sql", sql.strip(), "```", "",
        "## 结果", "",
    ]
    if not rows:
        lines.append("（空结果集）")
    else:
        cols = list(rows[0].keys())
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "|".join(["---"] * len(cols)) + "|")
        for r in rows:
            lines.append("| " + " | ".join(str(r[c]) if r[c] is not None else "NULL" for c in cols) + " |")
        lines.append("")
        lines.append(f"行数：{len(rows)}")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"OK rows={len(rows)} path={out_path}")


def cmd_script(sql: str, out: str):
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join([
        "# 待执行 SQL 脚本", "",
        "> ⚠️ 以下 SQL 含写操作，**请用户手动在数据库客户端执行**，db-query Skill 不自动跑。", "",
        "```sql", sql.strip(), "```", "",
        "执行后请回复 \"已执行\" 让流程继续。",
    ])
    out_path.write_text(body, encoding="utf-8")
    print(f"OK script_path={out_path}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("query", "script"):
        p = sub.add_parser(name)
        p.add_argument("--sql", required=True)
        p.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "query":
        cmd_query(args.sql, args.out)
    else:
        cmd_script(args.sql, args.out)


if __name__ == "__main__":
    main()
