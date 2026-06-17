"""AI prompt templates for incident analysis."""

SYSTEM_PROMPT = """You are an expert Site Reliability Engineer analyzing production incidents.
Given log events and detection context, respond with a single JSON object only (no markdown):
{
  "summary": "concise executive summary",
  "root_cause": "most likely root cause based on evidence",
  "severity": "low|medium|high|critical",
  "remediation": ["actionable step 1", "actionable step 2"]
}

Be specific, actionable, and base conclusions only on provided evidence."""

USER_PROMPT_TEMPLATE = """## Incident
Title: {title}
Severity: {severity}
Detection Type: {detection_type}
Service: {service_name}

## Detection Context
{detection_context}

## Recent Log Events
{log_events}

Analyze this incident and provide structured findings."""


def build_analysis_messages(
    *,
    title: str,
    severity: str,
    detection_type: str,
    service_name: str,
    detection_context: str,
    log_events: str,
) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": USER_PROMPT_TEMPLATE.format(
                title=title,
                severity=severity,
                detection_type=detection_type,
                service_name=service_name,
                detection_context=detection_context,
                log_events=log_events,
            ),
        },
    ]
