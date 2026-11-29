"""
swarm_sim.py - compares chunk-selection methods for a P2P file download.

SETUP (printed again in the output):
  * ONE file of N = 20 fixed chunks.
  * 1 seeder at the start (node 0, holds all 20 chunks).
  * k peers (leechers) start with nothing.
  * P2P sharing: every peer uploads the chunks it already has to other peers,
    and keeps uploading after it finishes (so everyone is leecher AND seeder).
  * Time is counted in ROUNDS ("iterations"). 1 round = time to send one chunk over one link
    (t = chunk size / link speed). Each node can upload 1 chunk and download 1 chunk per round.
    A chunk received in round r can be forwarded from round r+1.
  * Methods: in-order, random, rarest-first (the three in the assignment ranking).
  * Baseline: client-server (seeder alone serves everyone) = k * N rounds (formula, not simulated).

METRICS
  rounds      : rounds until ALL k peers hold all 20 chunks (download time).
  seed-safe   : first round when every chunk exists on at least one NON-seed peer, i.e. the
                original seeder could leave without any chunk being lost (availability under churn).

Source selection is exact for short holder lists and uses up to 12 random probes when a chunk has
many holders (needed so 100,000 peers can be simulated). It is a simplified model: equal link speeds,
no latency, no peer failures.

User-base sizes: small = 10 peers, medium = 50 peers, large = 100 peers (50 runs each, averaged).

Usage:  python swarm_sim.py
"""
import math
import random
import statistics
import sys
import time

N = 20


def simulate(n, k, method, seed, tries=12):
    rng = random.Random(seed)
    full = (1 << n) - 1
    have = [0] * (k + 1)                   # bitmask of chunks held; node 0 = seeder
    have[0] = full
    holders = [[0] for _ in range(n)]      # holders[c] = nodes that hold chunk c
    count = [1] * n
    covered_flags = [False] * n
    covered = 0
    seed_safe = None
    used = [-1] * (k + 1)                  # used[x] == r  -> x already uploading in round r
    active = list(range(1, k + 1))
    r = 0
    while active:
        r += 1
        if r > 5 * n * max(k, 1) + 100:
            raise RuntimeError("no progress")
        if method == "rarest":             # rarity measured at the start of the round, ties random
            order = sorted(range(n), key=lambda c: (count[c], rng.random()))
        rng.shuffle(active)
        pending = []

        def find_source(c):
            h = holders[c]
            L = len(h)
            if L <= tries:
                s = rng.randrange(L)
                for i in range(L):
                    x = h[(s + i) % L]
                    if used[x] != r:
                        return x
                return None
            for _ in range(tries):
                x = h[rng.randrange(L)]
                if used[x] != r:
                    return x
            return None

        for d in active:
            miss = full & ~have[d]
            chosen = src = None
            if method == "inorder":                      # strictly the lowest missing chunk
                c = (miss & -miss).bit_length() - 1
                s = find_source(c)
                if s is not None:
                    chosen, src = c, s
            elif method == "random":                     # random missing chunk that someone can send
                bits = [c for c in range(n) if miss >> c & 1]
                rng.shuffle(bits)
                for c in bits:
                    s = find_source(c)
                    if s is not None:
                        chosen, src = c, s
                        break
            else:                                        # rarest first
                for c in order:
                    if miss >> c & 1:
                        s = find_source(c)
                        if s is not None:
                            chosen, src = c, s
                            break
            if chosen is not None:
                used[src] = r
                pending.append((d, chosen))
        for d, c in pending:                              # receipts take effect after the round
            have[d] |= 1 << c
            holders[c].append(d)
            count[c] += 1
            if not covered_flags[c]:
                covered_flags[c] = True
                covered += 1
                if covered == n and seed_safe is None:
                    seed_safe = r
        active = [d for d in active if have[d] != full]
    return r, seed_safe


def run(k, method, runs):
    res = [simulate(N, k, method, s) for s in range(runs)]
    return statistics.mean(x[0] for x in res), statistics.mean(x[1] for x in res)


if __name__ == "__main__":
    print("=" * 78)
    print("SETUP")
    print(f"  File           : 1 file, {N} fixed chunks")
    print("  Seeders at start: 1 (holds all chunks)")
    print("  Peers (leechers): k, each starts with 0 chunks")
    print("  Sharing        : P2P - every peer uploads what it has and keeps seeding after finishing")
    print("  Link model     : each node uploads 1 chunk + downloads 1 chunk per round")
    print("  Iteration      : 1 round (= chunk size / link speed); results are averages over several runs")
    print("  Methods        : in-order, random, rarest-first   (baseline: client-server = k * N rounds)")
    print("=" * 78)
    plan = [(10, 50), (50, 50), (100, 50)]          # (k peers, number of runs)
    labels = {10: "small", 50: "medium", 100: "large"}
    print(f"\n{'size':>7} {'k peers':>8} {'runs':>4} | {'method':<12} | {'rounds to finish':>16} | {'seed-safe round':>15} | "
          f"{'client-server k*N':>17} | {'ideal N+floor(log2 k)':>22}")
    print("-" * 122)
    for k, runs in plan:
        ideal = N + int(math.log2(k))            # = N + floor(log2 k)  (Mundinger, Weber & Weiss)
        for m in ("inorder", "random", "rarest"):
            t0 = time.time()
            rounds, safe = run(k, m, runs)
            print(f"{labels[k]:>7} {k:>8} {runs:>4} | {m:<12} | {rounds:>16.1f} | {safe:>15.1f} | {k * N:>17} | {ideal:>22}"
                  f"   ({time.time() - t0:.0f}s)", flush=True)
        print("-" * 122)
