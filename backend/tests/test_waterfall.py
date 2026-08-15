from decimal import Decimal

import pytest

from proofrail.models import CaseFacts, Interpretation, WaterfallTerms
from proofrail.waterfall import calculate_distribution


def test_economic_interpretation_reconciles_all_three_tiers() -> None:
    result = calculate_distribution(
        CaseFacts(), WaterfallTerms(), Interpretation.ECONOMIC_INTENT
    )

    assert result.limited_partner_total == Decimal("2550000.00")
    assert result.general_partner_total == Decimal("450000.00")
    assert result.total_distributed == Decimal("3000000.00")
    assert len(result.lines) == 3
    assert all(check.passed for check in result.checks)


def test_literal_interpretation_materially_changes_the_run() -> None:
    economic = calculate_distribution(
        CaseFacts(), WaterfallTerms(), Interpretation.ECONOMIC_INTENT
    )
    literal = calculate_distribution(CaseFacts(), WaterfallTerms(), Interpretation.LITERAL_TEXT)

    assert len(literal.lines) == 2
    assert literal.general_partner_total != economic.general_partner_total
    assert literal.total_distributed == economic.total_distributed


@pytest.mark.parametrize("cash", ["0.00", "100.00", "999999.99", "1100000.00"])
def test_conservation_below_first_tier(cash: str) -> None:
    facts = CaseFacts(distributable_cash=Decimal(cash))
    result = calculate_distribution(facts, WaterfallTerms(), Interpretation.ECONOMIC_INTENT)

    assert result.total_distributed == Decimal(cash)
    assert all(check.passed for check in result.checks)


def test_prior_distributions_are_an_explicit_mvp_boundary() -> None:
    with pytest.raises(ValueError, match="first distribution"):
        calculate_distribution(
            CaseFacts(prior_lp_distributions=Decimal("1.00")),
            WaterfallTerms(),
            Interpretation.ECONOMIC_INTENT,
        )
