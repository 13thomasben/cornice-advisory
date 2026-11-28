# text_to_insight | NARRATIVE (document archive: 10-K risk factors) | question 2 of 3 | STATUS: NO RESULT — 2 attempts, both timed out at the 60s MCP client limit | price: unknown (each timed-out attempt may or may not have been billed at the narrative rate of 100 units observed on question 1) | last_data_refresh n/a | entities: none returned

## Question (asked verbatim twice)
In recent 10-K risk factor sections, how do companies in staffing, professional services, advertising agencies, legal services, call centers and vertical SaaS describe the risk that AI disrupts their business model or pricing? Name companies and summarize the specific mechanisms they fear.

## Attempt log
- Attempt 1: MCP timeout after 60s ("outcome unknown: may have finished, may still be running, or may never have started").
- Attempt 2 (single permitted retry, verbatim): MCP timeout after 60s, same message.
- Stopped per budget rules (retry once, never exceed 3 successful billed calls). No table, no metadata returned.

## Free-discovery notes
- search_entities with entity_representations secfiling10k / transcript / bullbearargument returned no entities for thematic queries, nor for company names (Concentrix, Robert Half). Archive coverage for these document types cannot be pre-validated via free tools.
- The 10-K risk-factor question likely spans very large documents across six sectors; a narrower per-sector or per-company phrasing may fit inside the 60s window on a future run.
