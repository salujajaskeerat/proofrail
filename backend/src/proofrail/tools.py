"""Small, replaceable tool boundary for contract extraction."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from proofrail.models import ExtractedTerms, Interpretation, SourceReference, WaterfallTerms


class RetryableToolError(RuntimeError):
    """A temporary tool failure that policy may retry safely."""


class ContractExtractor(Protocol):
    """Port implemented by an LLM-backed or fixture-backed contract reader."""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    def extract(self) -> ExtractedTerms: ...


@dataclass
class FiledContractExtractor:
    """Deterministic fixture representing structured extraction from the SEC filing.

    The fixture keeps the repository runnable without credentials. A production adapter
    can implement ``ContractExtractor`` with any model provider while preserving the same
    typed, evidence-bearing output.
    """

    fail_first_attempt: bool = False
    _attempts: int = 0

    @property
    def name(self) -> str:
        return "filed-contract-extractor"

    @property
    def version(self) -> str:
        return "fixture-2024.10"

    def extract(self) -> ExtractedTerms:
        self._attempts += 1
        if self.fail_first_attempt and self._attempts == 1:
            raise RetryableToolError("upstream model gateway timed out")
        return ExtractedTerms(
            terms=WaterfallTerms(),
            source=SourceReference(
                document="Limited Partnership Agreement of Klondike Royalties II, LP",
                section="Article IV §4.2(a)(i)-(iii)",
                filing_url=(
                    "https://www.sec.gov/Archives/edgar/data/2028792/"
                    "000202879224000001/ppm.pdf"
                ),
                pdf_page=104,
            ),
            confidence=Decimal("0.91"),
            ambiguity=(
                "Section 4.2(a)(ii) can be read as testing tier-two GP distributions alone, "
                "or cumulative GP distributions across tiers one and two."
            ),
            candidate_interpretations=(
                Interpretation.ECONOMIC_INTENT,
                Interpretation.LITERAL_TEXT,
            ),
        )
