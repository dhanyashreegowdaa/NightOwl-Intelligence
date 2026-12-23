"""Phased 90-day proposed execution roadmap linking directly to CFO Memo v1.1 experiment design."""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.schemas import ActionItem


def build_execution_roadmap(
    cfo_summary: dict[str, Any] | None = None,
    worst_city_loss: str = "Gurugram",
) -> list[ActionItem]:
    """Build proposed 0–7 / 8–30 / 31–60 / 61–90d action plan requiring human approval."""
    n_bonf = 7415
    if cfo_summary and isinstance(cfo_summary.get("experiment"), dict):
        n_bonf = int(cfo_summary["experiment"].get("illustrative_n_per_arm_mde_5inr_bonf", 7415))

    return [
        ActionItem(
            action_id="ACT-01",
            phase_window="Days 0–7",
            title="Discontinue Unconditional Free Night Delivery",
            description=(
                "Approve sunsetting blanket ₹0 night delivery promotions pending controlled pricing validation. "
                "The observed 42,000-user experiment showed +14.85% orders but −₹12.48 variable CM/user (no statistically significant conversion increase detected)."
            ),
            owner_role="CFO & Head of Growth",
            approval_required=True,
            approval_level="Exec Committee (Human Approval Required)",
            dependencies=[],
            measurable_exit_gate="Blanket free-delivery promo deactivated; baseline fee tracking live for all 16 night-enabled stores.",
            classification="PROPOSED",
        ),
        ActionItem(
            action_id="ACT-02",
            phase_window="Days 0–7",
            title="Resolve Actual Refund Accounting & Cost Avoidability Audit",
            description=(
                "Confirm true net refund reversal rate with Finance (closing Scenario A vs. B vs. C ₹3.79L gap) "
                "and audit store-level night fixed-cost contracts (staffing, utilities, leases) across all 16 hubs."
            ),
            owner_role="Financial Controller & COO",
            approval_required=True,
            approval_level="CFO Sign-Off",
            dependencies=[],
            measurable_exit_gate="Signed refund recovery memo + store-by-store avoidable fixed-cost % table (replacing illustrative 70% assumption).",
            classification="PROPOSED",
        ),
        ActionItem(
            action_id="ACT-03",
            phase_window="Days 8–30",
            title="Audit Experiment Assignment Pipeline & Pre-Register 3-Arm Pilot",
            description=(
                f"Document deterministic randomization logic before launch. Pre-register the CFO Memo v1.1 proposed 3-arm design "
                f"(control vs. modest fee vs. conditional MOV waiver — illustrative n={n_bonf:,}/arm at Bonferroni α=0.025, 80% power for ₹5 MDE; "
                f"verify eligible active base first, do not assume all 42,000 remain eligible). Establish predefined non-inferiority margin before launch if testing non-inferiority."
            ),
            owner_role="Analytics Lead & Head of Growth",
            approval_required=True,
            approval_level="CFO + VP Engineering Approval",
            dependencies=["ACT-01", "ACT-02"],
            measurable_exit_gate="Pre-registered protocol with primary metric (night variable CM/user), guardrails, Bonferroni α=0.025, and audited assignment hash.",
            classification="PROPOSED",
        ),
        ActionItem(
            action_id="ACT-04",
            phase_window="Days 8–30",
            title=f"Diagnostic Store-Cost & Catchment Audit ({worst_city_loss} & Hyderabad)",
            description=(
                "Evaluate fixed-cost avoidability, rider wait times, and same-city hub distances in lower-density markets "
                "before proposing any temporary night-hour pause. Benchmark operational routines from SBEN01."
            ),
            owner_role="City Ops Leads & COO",
            approval_required=True,
            approval_level="COO / Exec Review (No Auto-Closure)",
            dependencies=["ACT-02"],
            measurable_exit_gate="Store-level P&L + catchment overlap report submitted for human review.",
            classification="PROPOSED",
        ),
        ActionItem(
            action_id="ACT-05",
            phase_window="Days 31–60",
            title="Execute Controlled 3-Arm Pricing / MOV Pilot & Rider Batching Trial",
            description=(
                "Run 4-week randomized pilot testing proposed conditional fee/MOV hypotheses (e.g., ₹550–₹700 MOV or modest ₹10–₹15 fee — "
                "untested hypotheses, not validated optima) alongside night rider batching experiments targeting < ₹55/order without breaching SLA."
            ),
            owner_role="Head of Growth & Fleet Ops",
            approval_required=True,
            approval_level="Weekly Steering Committee Gate",
            dependencies=["ACT-03"],
            measurable_exit_gate="Interim data quality & SRM checks pass; SLA attainment holds within guardrails; no unscheduled price leakage.",
            classification="PROPOSED",
        ),
        ActionItem(
            action_id="ACT-06",
            phase_window="Days 61–90",
            title="Stage-Gate Capital Allocation Decision (Scale, Hold, or Restructure)",
            description=(
                "Evaluate pilot ITT variable CM/user, verified refund recovery, audited avoidable fixed costs, and rolling 14-day forecast WAPE. "
                "Approve network expansion ONLY if verified post-fixed CM/order >= ₹0 across core pilot markets under actual refund accounting."
            ),
            owner_role="CFO & Executive Committee",
            approval_required=True,
            approval_level="Board / Exec Committee Decision Gate",
            dependencies=["ACT-04", "ACT-05"],
            measurable_exit_gate="Signed Go / Conditional Hold / Restructure memo backed by live pilot evidence.",
            classification="PROPOSED",
        ),
    ]
