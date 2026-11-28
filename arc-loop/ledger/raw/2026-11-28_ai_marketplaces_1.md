# framework_to_insight | insight 235536 GPT Count (topic 40739 Product Catalog - Gpt Store, webcontent) | entities 203 (company: OpenAI) | ww | quarter | 2024-01-01..2026-12-31 (server capped end at 2026-11-27) | count_distinct | price 290.9 (!! 58x the 4.99 calibration; Daily Usage 1287.91 / 2000.0 after this call; balance 1002.99) | last_data_refresh 2026-11-28T11:58:32 | rows 12
# question passed: "Quarterly count of distinct GPTs listed in OpenAI's GPT Store from Q1 2024 through Q4 2026, broken down by the GPT application category column (categories)..." -> breakdown came back as a single UNCATEGORIZED column (OpenAI-authored GPTs carry no category tag).
# INTERPRETATION: entity OpenAI (company) is linked via company_id = GPT author, so this series is OpenAI's FIRST-PARTY GPT lineup ("By ChatGPT" section), NOT the store-wide catalog. Only entity available for 235536 is OpenAI; third-party GPTs are not entity-linked.
# PARTIAL PERIODS: 2024Q1 starts 2024-02-15 (partial at the start); 2026Q4 holds only 2026-10-01..2026-11-27 (partial, dropped). Last COMPLETE period used = 2026Q3 (2026-09-30).
## Verbatim table returned
| QUARTER   |   UNCATEGORIZED |
|:----------|----------------:|
| 2024Q1    |              16 |
| 2024Q2    |              11 |
| 2024Q3    |              11 |
| 2024Q4    |              11 |
| 2025Q1    |              11 |
| 2025Q2    |              18 |
| 2025Q3    |              16 |
| 2025Q4    |              18 |
| 2026Q1    |              18 |
| 2026Q2    |              24 |
| 2026Q3    |              18 |
| 2026Q4    |              11 |
## Normalized for momentum.py (quarter end dates)
| DATE       | ENTITY REPRESENTATION | ENTITY ID | ENTITY NAME | GPT COUNT |
|:-----------|:----------------------|----------:|:------------|----------:|
| 2024-03-31 | company               |       203 | OpenAI      |        16 |
| 2024-06-30 | company               |       203 | OpenAI      |        11 |
| 2024-09-30 | company               |       203 | OpenAI      |        11 |
| 2024-12-31 | company               |       203 | OpenAI      |        11 |
| 2025-03-31 | company               |       203 | OpenAI      |        11 |
| 2025-06-30 | company               |       203 | OpenAI      |        18 |
| 2025-09-30 | company               |       203 | OpenAI      |        16 |
| 2025-12-31 | company               |       203 | OpenAI      |        18 |
| 2026-03-31 | company               |       203 | OpenAI      |        18 |
| 2026-06-30 | company               |       203 | OpenAI      |        24 |
| 2026-09-30 | company               |       203 | OpenAI      |        18 |
| 2026-12-31 | company               |       203 | OpenAI      |        11 |
