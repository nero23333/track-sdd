"""Snowflake ID generator compatible with Twitter-style 64-bit layout.

Layout: 1 sign bit | 41 timestamp bits | 5 datacenter bits | 5 worker bits | 12 sequence bits
Epoch: 2020-01-01 00:00:00 UTC (a common default; adjust if your backend uses a different epoch).
"""
import argparse
import sys
import time
import threading

EPOCH_MS = 1577836800000  # 2020-01-01 UTC
WORKER_BITS = 5
DATACENTER_BITS = 5
SEQUENCE_BITS = 12

MAX_WORKER = (1 << WORKER_BITS) - 1
MAX_DATACENTER = (1 << DATACENTER_BITS) - 1
MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1

WORKER_SHIFT = SEQUENCE_BITS
DATACENTER_SHIFT = SEQUENCE_BITS + WORKER_BITS
TIMESTAMP_SHIFT = SEQUENCE_BITS + WORKER_BITS + DATACENTER_BITS


class Snowflake:
    def __init__(self, worker_id: int, datacenter_id: int):
        if not 0 <= worker_id <= MAX_WORKER:
            raise ValueError(f"worker_id must be 0..{MAX_WORKER}")
        if not 0 <= datacenter_id <= MAX_DATACENTER:
            raise ValueError(f"datacenter_id must be 0..{MAX_DATACENTER}")
        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self._last_ts = -1
        self._seq = 0
        self._lock = threading.Lock()

    def _now_ms(self) -> int:
        return int(time.time() * 1000)

    def next_id(self) -> int:
        with self._lock:
            ts = self._now_ms()
            if ts < self._last_ts:
                # Clock moved backwards; wait it out
                time.sleep((self._last_ts - ts) / 1000.0)
                ts = self._now_ms()
            if ts == self._last_ts:
                self._seq = (self._seq + 1) & MAX_SEQUENCE
                if self._seq == 0:
                    while ts <= self._last_ts:
                        ts = self._now_ms()
            else:
                self._seq = 0
            self._last_ts = ts
            return (
                ((ts - EPOCH_MS) << TIMESTAMP_SHIFT)
                | (self.datacenter_id << DATACENTER_SHIFT)
                | (self.worker_id << WORKER_SHIFT)
                | self._seq
            )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--worker", type=int, default=1)
    ap.add_argument("--datacenter", type=int, default=1)
    args = ap.parse_args()

    if args.count < 1:
        print("count must be >= 1", file=sys.stderr)
        sys.exit(1)

    gen = Snowflake(args.worker, args.datacenter)
    for _ in range(args.count):
        print(gen.next_id())


if __name__ == "__main__":
    main()
