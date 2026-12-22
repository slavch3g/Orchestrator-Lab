# DEV-authored QA1 timing amendments for independent QA2 verification

Authority: [timing decision](https://linear.app/ai-reference-library/issue/LLM-160#comment-b2b671ad)
and [LLM-160-only test-edit exception](https://linear.app/ai-reference-library/issue/LLM-160#comment-e80a3d2b).
The original scenarios and baseline failures remain in Git history at `b1ee703`.
No QA1 round trip, deleted cases, skips or deadline changes.

| Amendment | Previous expectation/source | New expectation/source | Reason and evidence |
| --- | --- | --- | --- |
| `test_timing.py`, command beyond-ten-second case | Both signs of 10.001 seconds HOLD after ±10 PASS | Same offsets PASS plus explicit warning; removing send evidence HOLD with `incomplete_claim_round_trip` | Numeric cutoff superseded. Complete accepted RPC binds event, command, assignment and service claim to local send/receive; native history and persisted status remain mandatory. |
| `test_timing.py`, clean/contested beyond-ten-second case | Both signs of 10.001 seconds HOLD after ±10 PASS | Same four cases PASS plus warning; local receipt after A3 request HOLD with `reservation_after_request` | Committed intent, reserve response, settled predecessor, winning request and independent native history prove order. Clock disagreement cannot excuse a local reversal. |
| `support.py`, command fixture | Matching acceptance receipt had receive time only | Add independently declared synthetic send 102.9 + offset and service claim 103; preserve original receive 103.5 + offset | Full interval proof permits checking send ≤ claim ≤ receive on the calibrated timeline, separate from transit delay. No receipt is invented in production. |
| `support.py`, handoff fixture | Native frame/history and observer time, no reserve response | Supply separately declared synthetic reservation and predecessor response through the actual observer boundary; retain original frames, history, offsets, delays and request | Establish each applicable causal link instead of treating nearby clocks as proof. Foreign/missing history, late intent, early request, race and settings negatives remain intact. |
| `TIMESTAMP-INVENTORY.md` | Historical inclusive ten-second policy | Append current causal-policy inventory; preserve historical classification below | Founder superseded cutoff only; real deadlines and local/transactional order remain strict. |

The command boundary assertion's explanatory text now names interval proof instead
of a time allowance. Original method names are retained to preserve case identity.
All changed expectations must be independently assessed by retained QA2. Local
verification totals and original/revised reproductions are recorded in the handoff.
