# ETHFALCON-512 inverse NTT: 4-lane design (work in progress, not submitted)

This is a new inverse NTT design with 4 lanes per word and an ingest that fuses the first two butterfly layers with the first radix-4 pass.

- Correct on all local tests: random, all-zero and all-(q-1) inputs, plus the out-of-range revert.
- Current result: 75,737 gas at 3,273 bytes. That is over the 2,378-byte code cap.
- Projected result after fitting the cap: about 70k gas. To be credited it would need at most 65,451 gas (frontier 71,351 minus the required 5,900), so it is not a valid ratchet step yet.

How it works:
1. Range check runs together with the ingest.
2. The first two GS layers (twiddles that vary per quad) are done in scalar with MULMOD. The results go into the lanes, and the first radix-4 tile runs on them while they are still on the stack.
3. A radix-4 tile pass at t=16.
4. One radix-8 pass covers t=64, 128 and 256, with n^-1 folded into its constants.
5. Egress does a bias add, then a per-lane MOD, packs the results and stores them overlapping.

Worst-case lane bound is 60.6 bits (see `bound3.py`).
