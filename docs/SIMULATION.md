# Chunk-Selection Simulation: Design Choices and Formulas

Simulation of one file of 20 chunks shared by 1 seeder and k peers, comparing in-order, random and rarest-first chunk selection. Code: swarm_sim.py.

## Simulation setup

| Setting | Value |
|---|---|
| File | 1 file, 20 fixed chunks |
| Seeders at the start | 1 (holds all 20 chunks) |
| Peers (leechers) | k = 10 (small), 50 (medium), 100 (large), each starting with 0 chunks |
| Sharing | P2P: every peer uploads the chunks it already has and keeps seeding after it finishes (everyone is leecher and seeder) |
| One iteration (round) | Time to send one chunk over one link; each node uploads 1 chunk and downloads 1 chunk per round |
| Runs | 50 runs per size, results averaged |
| Methods compared | In-order, random, rarest first (baseline: client-server) |

## Design choices and formulas used

| # | Design choice | Formula / rule used | Value in our simulation | Source |
|---|---|---|---|---|
| 1 | File split into fixed-size chunks | S = F / n | n = 20 chunks | Chunking as in BitTorrent pieces (BEP 3) |
| 2 | Time unit: one iteration = one round | t = S / B (chunk size / link speed) | 1 round = one chunk over one link | Kurose & Ross, transmission delay L/R (Chapter 1) |
| 3 | Link capacity per node | Each node uploads 1 chunk and downloads 1 chunk per round | Same for the seeder and every peer | Uplink-sharing model with equal upload capacities: Mundinger, Weber & Weiss (2008) |
| 4 | Starting state | 1 seeder holds all n chunks, k peers hold 0 | k = 10 (small), 50 (medium), 100 (large) | Same model as row 3 (one server, k users) |
| 5 | Client-server baseline (seeder serves everyone, no sharing) | T = k · n rounds (= k · n · t seconds) | 200 / 1000 / 2000 rounds | Kurose & Ross, Section 2.5: D_cs = max(N·F/u_s, F/d_min) |
| 6 | P2P sharing (peers upload what they hold and keep seeding): fluid lower bound | T ≥ max(F/u_s, F/d_min, k·F/(u_s + Σu_i)), about n · t with equal links | About 20 rounds | Kurose & Ross, Section 2.5: D_P2P |
| 7 | Ideal pipelined P2P time (reference line) | T = n + ⌊log₂ k⌋ rounds (= n + ⌈log₂(k+1)⌉ − 1) | 23 / 25 / 26 rounds | Mundinger, Weber & Weiss (2008) |
| 8 | In-order selection | Request the lowest-numbered missing chunk. Upper bound: T ≤ n · ⌈log₂(k+1)⌉ rounds | Measured: 49.1 / 73.4 / 84.2 rounds | Bound derived by us; measured with swarm_sim.py |
| 9 | Random selection | Request a random missing chunk that some free node holds. No closed form, so measured | Measured: 26.5 / 29.4 / 30.8 rounds | swarm_sim.py |
| 10 | Rarest-first selection | count(c) = number of nodes holding chunk c. Request the missing chunk with the smallest count(c). No closed form, so measured | Measured: 24.3 / 27.8 / 29.1 rounds | Cohen (2003); Legout, Urvoy-Keller & Michiardi (2006); swarm_sim.py |
| 11 | Download time metric | T = round when all k peers hold all n chunks. Reported value = (1/R) · Σ Tᵢ over R runs | R = 50 runs per size | swarm_sim.py (our metric) |
| 12 | Availability metric (seed-safe round) | r* = smallest r such that every chunk has at least one holder other than the seeder | Rarest first 20.0 in all sizes; random 22.8 to 23.3; in-order 45.8 to 77.4 | Our metric (swarm_sim.py) |
| 13 | Speed-up over client-server | Speed-up = (k · n) / T_method | Rarest first: 200/24.3 ≈ 8.2×, 1000/27.8 ≈ 36.0×, 2000/29.1 ≈ 68.7× | Derived by us |
| 14 | Converting rounds to seconds | Time (s) = rounds × S / B | Example: S = 128 KB at 1 MB/s gives t = 0.125 s per round | Kurose & Ross, transmission delay L/R (Chapter 1) |

## Results

Rounds until all k peers hold all 20 chunks (average of 50 runs):

| Size | k peers | In-order | Random | Rarest first | Client-server (k·n) | Ideal (n + ⌊log₂ k⌋) |
|---|---|---|---|---|---|---|
| Small | 10 | 49.1 | 26.5 | 24.3 | 200 | 23 |
| Medium | 50 | 73.4 | 29.4 | 27.8 | 1000 | 25 |
| Large | 100 | 84.2 | 30.8 | 29.1 | 2000 | 26 |

Seed-safe round (first round at which every chunk exists on at least one non-seed peer, so the original seeder could leave without losing a chunk):

| Size | k peers | In-order | Random | Rarest first |
|---|---|---|---|---|
| Small | 10 | 45.8 | 22.8 | 20.0 |
| Medium | 50 | 67.5 | 23.1 | 20.0 |
| Large | 100 | 77.4 | 23.3 | 20.0 |

## Limitations

- Equal link speeds, one upload and one download per round, no latency.
- No peers joining or leaving during a download. Only the seed-safe round touches churn.
- For chunks with many holders the script samples up to 12 random holders instead of checking all of them. This is exact for short holder lists and a small approximation near the end of a download.
- Numbers are rounds from a model, not measured network times.

## References

1. J. F. Kurose and K. W. Ross, Computer Networking: A Top-Down Approach, Chapter 1 (transmission delay) and Section 2.5 (P2P file distribution). Check the section number in your edition.
2. J. Mundinger, R. Weber and G. Weiss, "Optimal Scheduling of Peer-to-Peer File Dissemination," Journal of Scheduling, vol. 11, no. 2, pp. 105-120, 2008. DOI 10.1007/s10951-007-0017-9. https://arxiv.org/abs/cs/0606110
3. A. Legout, G. Urvoy-Keller and P. Michiardi, "Rarest First and Choke Algorithms Are Enough," ACM IMC 2006, pp. 203-216. DOI 10.1145/1177080.1177106. https://arxiv.org/abs/cs/0609026
4. B. Cohen, "Incentives Build Robustness in BitTorrent," Workshop on Economics of Peer-to-Peer Systems, 2003. (Not link-checked; verify before citing.)
5. BitTorrent Enhancement Proposal 3 (BEP 3), The BitTorrent Protocol Specification. https://www.bittorrent.org/beps/bep_0003.html
