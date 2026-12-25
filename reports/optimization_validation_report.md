# Optimization Validation Report (Phase 9.3)

- **Engine:** Multi-start SLSQP (`8` starts × integer store-nights) reusing `src.dashboard.simulator.compute_scenario` (`tests/test_optimization.py` PASS).
- **Key Baseline Results (Scen A, illustrative default bounds):** `balanced_multi_lever` `FEASIBLE_LOCAL` (`5.59%` RMS, `2/10` stress viable), `demand_led` (`44.18%` RMS), `basket_led` (`20.59%` RMS), `fixed_cost_reduction` (`30.64%` RMS), `fee_restoration` & `rider_efficiency` `INFEASIBLE` within default caps.
- **Locked-Volume Break-Even:** `FEASIBLE_LOCAL` at `32.75 orders/sn` (`6.69%` RMS).
- **Caveats:** Local optimality only (`FEASIBLE_LOCAL`), illustrative bounds & weights, deterministic stress counts (`2/10`) are NOT probabilities.
