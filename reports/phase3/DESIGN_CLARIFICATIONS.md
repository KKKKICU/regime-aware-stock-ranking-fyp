# Implementation clarifications / repair record

These clarify mechanics,not parameters selected from performance. No approved stock
ranker or existing artifact is modified.

- E1 means equal CAPITAL per correlation cluster,not mathematical risk parity or equal
  Euler risk contribution. The plan's phrase “risk capital” should not imply otherwise.
- Daily interventions use the existing style of a ten-percentage-point actual-versus-
  desired exposure trigger; monthly decisions always rebalance. This constant was in
  the registered source before risk outcomes; the prose plan did not explicitly repeat
  it. Hysteresis starts from full desired exposure. A queued delayed order is not stacked
  with redundant daily orders. These are fixed mechanics,not post-result tuning.
- Full/fixed50 controls rebalance ONLY monthly and keep intervening merger proceeds
  in cash. The initial implementation could have reinvested a large cash exit midmonth.
  It was corrected before any risk-case outcomes were produced; a regression covers
  the event. Run134955370931Z was interrupted for this correction; no risk financial
  results had been generated. Completed B1 and partial Ridge models are preserved.
- First run134743649997Z fitted16B1 models but financial result serialization raised
  duplicate bps TypeError. Those fits are reused via hashes/training fingerprints.
  Partial Ridge files from the interrupted second run are reused only after independent
  weighted normal-equation/scaler/target checks. New fit checkpoints are saved perfit.
- Final registered execution is135314297444Z. Earlier failed/interrupted directories
  and logs remain,not relabelled as complete. Native models do not change to improve
  returns. Reused model counts are distinct from newly fitted counts.
- Two-session delay uses information_decision for the original signal and submits the
  precommitted instruction one session later; the engine still checks next-close order
  execution. A zero-cost initial cash row preserves the common comparison start.
- Corporate actions still use the canonical evidence-gated ExitBook. A cash-only rule
  does not pretend a terminated basket can be repurchased; stale nonmember/terminated
  re-entry is blocked until monthly refresh. Missing actual held marks still fail.
- Historical ETF and cash-rate histories are not supplied in the LSEG panel. No bond,
  gold,sectorETF or Treasury income is fabricated. Zero-yield cash is the explicit
  defensive asset; no claim it is the best available real-world defensive asset.
