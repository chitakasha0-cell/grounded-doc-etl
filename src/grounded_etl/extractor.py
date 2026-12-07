"""Source-grounded structured extraction with verified character-offset spans."""

from __future__ import annotations

import re
import uuid

from pydantic import BaseModel, Field

_SERVICE_RE = re.compile(r"\b(?:service|component|gateway|cluster)\s*[:=]?\s*([a-z0-9][a-z0-9_-]{2,})", re.IGNORECASE)
_SEVERITY_RE = re.compile(r"\b(critical|high|medium|low)\b", re.IGNORECASE)
_REGION_RE = re.compile(r"\b(us-east-1|us-west-2|eu-central-1|ap-south-1|global)\b", re.IGNORECASE)
_USD_RE = re.compile(r"(?:\$|USD\s*)(\d[\d,]*(?:\.\d{1,2})?)")


class FieldGrounding(BaseModel):
    """Exact character-offset provenance pointer back into the raw document."""

    field_name: str
    value: str
    start_char: int
    end_char: int
    quote: str
    verified: bool = False


class IncidentRecord(BaseModel):
    """Strict structured incident schema extracted from unstructured alerts."""

    incident_id: str = Field(default_factory=lambda: f"ext-{uuid.uuid4().hex[:8]}")
    title: str
    service: str
    severity: str
    region: str
    impact_usd: float = 0.0
    summary: str
    source_text: str
    groundings: list[FieldGrounding] = Field(default_factory=list)


def verify_grounding(source_text: str, grounding: FieldGrounding) -> bool:
    """Verify exact substring match at `[start_char:end_char]`."""
    if grounding.start_char < 0 or grounding.end_char > len(source_text):
        return False
    if grounding.start_char >= grounding.end_char:
        return False
    return source_text[grounding.start_char : grounding.end_char] == grounding.quote


def _span_from_match(source_text: str, field_name: str, match: re.Match[str], value_group: int = 1) -> FieldGrounding:
    start, end = match.span(value_group)
    quote = source_text[start:end]
    g = FieldGrounding(
        field_name=field_name,
        value=quote,
        start_char=start,
        end_char=end,
        quote=quote,
    )
    g.verified = verify_grounding(source_text, g)
    return g


class GroundedExtractor:
    """Extracts structured IncidentRecords with character-exact source spans."""

    def extract(self, title: str, source_text: str) -> IncidentRecord:
        groundings: list[FieldGrounding] = []

        svc_m = _SERVICE_RE.search(source_text)
        if svc_m:
            service = svc_m.group(1)
            groundings.append(_span_from_match(source_text, "service", svc_m, 1))
        else:
            service = "unknown-service"

        sev_m = _SEVERITY_RE.search(source_text)
        if sev_m:
            severity = sev_m.group(1).lower()
            groundings.append(_span_from_match(source_text, "severity", sev_m, 1))
        else:
            severity = "medium"

        reg_m = _REGION_RE.search(source_text)
        if reg_m:
            region = reg_m.group(1).lower()
            groundings.append(_span_from_match(source_text, "region", reg_m, 1))
        else:
            region = "global"

        usd_m = _USD_RE.search(source_text)
        if usd_m:
            impact_usd = float(usd_m.group(1).replace(",", ""))
            groundings.append(_span_from_match(source_text, "impact_usd", usd_m, 0))
        else:
            impact_usd = 0.0

        first_line = source_text.strip().splitlines()[0][:180] if source_text.strip() else title
        return IncidentRecord(
            title=title,
            service=service,
            severity=severity,
            region=region,
            impact_usd=impact_usd,
            summary=first_line,
            source_text=source_text,
            groundings=groundings,
        )
