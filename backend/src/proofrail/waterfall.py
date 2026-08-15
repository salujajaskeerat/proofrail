"""Deterministic implementation of the filed Klondike distribution terms."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from proofrail.models import (
    AllocationLine,
    CaseFacts,
    CheckResult,
    Interpretation,
    WaterfallResult,
    WaterfallTerms,
)

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _money(value: Decimal) -> Decimal:
    """Round monetary outputs to cents using a disclosed, stable convention."""

    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _split(gross: Decimal, gp_rate: Decimal) -> tuple[Decimal, Decimal]:
    """Allocate rounding residue to the LP so the split conserves every cent."""

    gp = _money(gross * gp_rate)
    return gross - gp, gp


def calculate_distribution(
    facts: CaseFacts,
    terms: WaterfallTerms,
    interpretation: Interpretation,
) -> WaterfallResult:
    """Apply Section 4.2(a) to the single-LP demonstration case.

    The source clause is ambiguous about whether the tier-two test includes GP
    distributions from tier one. The caller must supply the reviewed interpretation;
    this function never guesses. All inputs and outputs are exact ``Decimal`` values.
    """

    if facts.prior_lp_distributions != ZERO or facts.prior_gp_distributions != ZERO:
        raise ValueError(
            "The MVP supports a first distribution only; prior distributions must be zero"
        )
    if facts.distributable_cash < ZERO or facts.unreturned_capital < ZERO:
        raise ValueError("Capital and distributable cash must be non-negative")

    remaining = _money(facts.distributable_cash)
    lines: list[AllocationLine] = []

    lp_target = _money(facts.unreturned_capital * (Decimal(1) + terms.preferred_return_rate))
    tier_one_gp_at_target = _money(lp_target * terms.tier_one_gp_rate / terms.tier_one_lp_rate)
    tier_one_required = lp_target + tier_one_gp_at_target
    tier_one_gross = min(remaining, tier_one_required)

    if tier_one_gross == tier_one_required:
        tier_one_lp, tier_one_gp = lp_target, tier_one_gp_at_target
    else:
        tier_one_lp, tier_one_gp = _split(tier_one_gross, terms.tier_one_gp_rate)
    remaining -= tier_one_gross
    lines.append(
        AllocationLine(
            tier="1 · Preferred return",
            source_section="Article IV §4.2(a)(i)",
            gross_distribution=tier_one_gross,
            limited_partner=tier_one_lp,
            general_partner=tier_one_gp,
            rule="86.5% LP / 13.5% GP until the LP receives capital plus 10%",
        )
    )

    if remaining > ZERO and tier_one_gross == tier_one_required:
        spread = terms.tier_two_gp_rate - terms.carried_interest_rate
        if spread <= ZERO:
            raise ValueError("Tier-two GP rate must exceed the carried-interest target")

        if interpretation is Interpretation.ECONOMIC_INTENT:
            numerator = terms.carried_interest_rate * tier_one_gross - tier_one_gp
        else:
            numerator = terms.carried_interest_rate * tier_one_gross

        tier_two_required = _money(max(ZERO, numerator / spread))
        tier_two_gross = min(remaining, tier_two_required)
        tier_two_lp, tier_two_gp = _split(tier_two_gross, terms.tier_two_gp_rate)
        remaining -= tier_two_gross
        lines.append(
            AllocationLine(
                tier="2 · GP catch-up",
                source_section="Article IV §4.2(a)(ii)",
                gross_distribution=tier_two_gross,
                limited_partner=tier_two_lp,
                general_partner=tier_two_gp,
                rule="83.5% LP / 16.5% GP until the approved 15% test is met",
            )
        )

        if remaining > ZERO and tier_two_gross == tier_two_required:
            residual_lp, residual_gp = _split(remaining, terms.residual_gp_rate)
            lines.append(
                AllocationLine(
                    tier="3 · Residual split",
                    source_section="Article IV §4.2(a)(iii)",
                    gross_distribution=remaining,
                    limited_partner=residual_lp,
                    general_partner=residual_gp,
                    rule="85% LP / 15% GP thereafter",
                )
            )
            remaining = ZERO

    lp_total = sum((line.limited_partner for line in lines), start=ZERO)
    gp_total = sum((line.general_partner for line in lines), start=ZERO)
    total = lp_total + gp_total
    checks = (
        CheckResult(
            name="cash_conservation",
            passed=total == facts.distributable_cash,
            detail=f"LP {lp_total} + GP {gp_total} = {total}",
        ),
        CheckResult(
            name="non_negative_allocations",
            passed=all(
                line.limited_partner >= ZERO and line.general_partner >= ZERO for line in lines
            ),
            detail="Every tier allocation is greater than or equal to zero",
        ),
        CheckResult(
            name="source_coverage",
            passed=all(bool(line.source_section) for line in lines),
            detail="Every applied rule points to a governing contract section",
        ),
    )
    return WaterfallResult(
        interpretation=interpretation,
        lines=tuple(lines),
        limited_partner_total=lp_total,
        general_partner_total=gp_total,
        total_distributed=total,
        checks=checks,
    )
