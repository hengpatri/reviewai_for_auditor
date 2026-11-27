"""Rule IDs that were renamed or merged, so that runs from before and after the change can be read together.

Source: RULEBOOK_CHANGELOG.md, RB-2026.11.25. Applied only when the user asks for current IDs: a merge changes what a
rule covers, so the original IDs stay the default."""

ALIASES: dict[str, str] = {
    "QLT-CMP-03": "WRK-PRC-02",  # renamed on 25 Nov
    "WRK-EVD-04": "WRK-PRC-02",  # merged into WRK-PRC-02 on 25 Nov
    "WRK-XRF-06": "WRK-XRF-02",  # merged into WRK-XRF-02
}


def current(rule_id: str, use_current: bool) -> str:
    return ALIASES.get(rule_id, rule_id) if use_current else rule_id
