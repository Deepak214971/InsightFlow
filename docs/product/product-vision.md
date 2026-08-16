# Product Vision

## One-Sentence Vision

Transform unstructured team communication into structured, searchable project
intelligence that drives decisions, accountability, and early risk detection.

## The Problem

Project information is scattered across GitHub, Jira, Teams, Slack, email,
meeting notes, and documents. Critical decisions and risks are captured in
conversations and then lost. Teams discover problems late, miss ownership of
action items, and repeat past mistakes.

## The Solution

An intelligence platform that:

1. **Ingests** team communication from multiple channels.
2. **Extracts** decisions, action items, risks, dependencies, questions, and
   reusable knowledge using an AI analysis pipeline.
3. **Structures** the output through validation and human confirmation.
4. **Surfaces** the result in an executive dashboard with alerts and
   recommendations.

## Core Flow

```text
Team Communication
        |
        v
   AI Analysis
        |
        v
+------------------------------+
| Decisions                    |
| Action Items                 |
| Risks                        |
| Dependencies                 |
| Questions                    |
| Knowledge                    |
+--------------+---------------+
               |
               v
      Project Intelligence
               |
               v
   Recommendations & Alerts
```

## Guiding Principles

- **Trust through confirmation** - AI suggests, humans decide. LLM output never
  directly writes business data.
- **Evidence-backed** - every intelligence item links to its source message.
- **Intelligence over data** - the platform answers "what should we do?" not
  just "what happened?".
- **Provider-agnostic AI** - the LLM layer is a pluggable abstraction.
- **Small MVP, real value** - ship login, discussions, extraction, and a
  dashboard before broad integrations.

## Success Metrics

- % of action items with a confirmed owner
- Overdue action ratio
- Time-to-detection of new risks
- % of decisions logged and searchable
