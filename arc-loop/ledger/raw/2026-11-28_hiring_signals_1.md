# framework_to_insight | insight 252 Number of Openings (topic 80 Job Openings, PredictLeads firmographics: career sites + job boards, 1.7K+ companies / 4K+ brands, weekly) | entities 64127 Amazon.com Inc., 64719 Tesla, 64268 Dell, 45584 Qualcomm Technologies Inc. (company) — AI/compute PLATFORM cohort | location_resolution ww | date_resolution quarter | 2024-01-01..2026-09-30 | aggregate mean | no other filters | price 177.207471 (!! 35x the 4.99 tier for an identical shape — price scales with underlying record volume of mega-employers; Daily Usage 1490.07/2000 after call; balance 687.14) | last_data_refresh 2026-11-23T11:21:38 | rows 44 | Entities line verified: "Amazon.com, Inc. (company), Tesla (company), Dell (company), Qualcomm Technologies Inc. (company)" | Insights line: "Number of Openings" (no misroute) | METRIC NOTE: aggregate=mean returns the quarterly MEAN of count_job_openings per underlying reporting cell (date x geography x salary band x contract type), i.e. posting INTENSITY per cell, not total open roles; treat levels as an index, read relative moves only
| DATE       | ENTITY REPRESENTATION   |   ENTITY ID | ENTITY NAME                |   NUMBER OF OPENINGS |
|:-----------|:------------------------|------------:|:---------------------------|---------------------:|
| 2024-03-31 | company                 |       45584 | Qualcomm Technologies Inc. |              2.52279 |
| 2024-03-31 | company                 |       64127 | Amazon.com, Inc.           |              3.33257 |
| 2024-03-31 | company                 |       64268 | Dell                       |              1.66044 |
| 2024-03-31 | company                 |       64719 | Tesla                      |              2.45259 |
| 2024-06-30 | company                 |       45584 | Qualcomm Technologies Inc. |              2.35883 |
| 2024-06-30 | company                 |       64127 | Amazon.com, Inc.           |              3.49201 |
| 2024-06-30 | company                 |       64268 | Dell                       |              1.59356 |
| 2024-06-30 | company                 |       64719 | Tesla                      |              2.71656 |
| 2024-09-30 | company                 |       45584 | Qualcomm Technologies Inc. |              2.68353 |
| 2024-09-30 | company                 |       64127 | Amazon.com, Inc.           |              3.8531  |
| 2024-09-30 | company                 |       64268 | Dell                       |              1.63568 |
| 2024-09-30 | company                 |       64719 | Tesla                      |              6.99221 |
| 2024-12-31 | company                 |       45584 | Qualcomm Technologies Inc. |              2.66775 |
| 2024-12-31 | company                 |       64127 | Amazon.com, Inc.           |              4.07476 |
| 2024-12-31 | company                 |       64268 | Dell                       |              1.63343 |
| 2024-12-31 | company                 |       64719 | Tesla                      |             12.8637  |
| 2025-03-31 | company                 |       45584 | Qualcomm Technologies Inc. |              2.59731 |
| 2025-03-31 | company                 |       64127 | Amazon.com, Inc.           |              4.4612  |
| 2025-03-31 | company                 |       64268 | Dell                       |              1.90361 |
| 2025-03-31 | company                 |       64719 | Tesla                      |              3.56845 |
| 2025-06-30 | company                 |       45584 | Qualcomm Technologies Inc. |              2.68525 |
| 2025-06-30 | company                 |       64127 | Amazon.com, Inc.           |              4.03981 |
| 2025-06-30 | company                 |       64268 | Dell                       |              1.88467 |
| 2025-06-30 | company                 |       64719 | Tesla                      |              3.92572 |
| 2025-09-30 | company                 |       45584 | Qualcomm Technologies Inc. |              2.49219 |
| 2025-09-30 | company                 |       64127 | Amazon.com, Inc.           |              2.97338 |
| 2025-09-30 | company                 |       64268 | Dell                       |              2.03449 |
| 2025-09-30 | company                 |       64719 | Tesla                      |              4.69997 |
| 2025-12-31 | company                 |       45584 | Qualcomm Technologies Inc. |              2.58675 |
| 2025-12-31 | company                 |       64127 | Amazon.com, Inc.           |              2.04085 |
| 2025-12-31 | company                 |       64268 | Dell                       |              1.70208 |
| 2025-12-31 | company                 |       64719 | Tesla                      |              1.76469 |
| 2026-03-31 | company                 |       45584 | Qualcomm Technologies Inc. |              2.40041 |
| 2026-03-31 | company                 |       64127 | Amazon.com, Inc.           |              2.01757 |
| 2026-03-31 | company                 |       64268 | Dell                       |              1.57063 |
| 2026-03-31 | company                 |       64719 | Tesla                      |              2.72759 |
| 2026-06-30 | company                 |       45584 | Qualcomm Technologies Inc. |              1.50827 |
| 2026-06-30 | company                 |       64127 | Amazon.com, Inc.           |              2.08084 |
| 2026-06-30 | company                 |       64268 | Dell                       |              1.37768 |
| 2026-06-30 | company                 |       64719 | Tesla                      |              3.3173  |
| 2026-09-30 | company                 |       45584 | Qualcomm Technologies Inc. |              1.41793 |
| 2026-09-30 | company                 |       64127 | Amazon.com, Inc.           |              2.56381 |
| 2026-09-30 | company                 |       64268 | Dell                       |              1.26477 |
| 2026-09-30 | company                 |       64719 | Tesla                      |              2.84469 |

## momentum.py --period quarter --today 2026-11-28 (last complete period 2026-09-30, none dropped)
| entity | lvl Q3'26 | lvl Q3'25 | yoy | yoy_prev | accel | seq QoQ | share | share_shift |
|---|---|---|---|---|---|---|---|---|
| Amazon.com, Inc. | 2.564 | 2.973 | -0.138 | -0.228 | +0.091 | +0.232 | 0.317 | +0.073 |
| Tesla | 2.845 | 4.700 | -0.395 | -0.328 | -0.067 | -0.142 | 0.352 | -0.034 |
| Qualcomm Technologies Inc. | 1.418 | 2.492 | -0.431 | -0.071 | -0.360 | -0.060 | 0.175 | -0.029 |
| Dell | 1.265 | 2.034 | -0.378 | +0.244 | -0.622 | -0.082 | 0.156 | -0.010 |
| COHORT (sum of 4 means) | 8.091 | 12.200 | -0.337 | -0.195 | -0.141 | -0.023 | | |
Q1-anchored YoY (2026-03-31 vs 2025-03-31): Amazon -0.548, Tesla -0.236, Dell -0.175, Qualcomm -0.076. Q2-anchored: Qualcomm -0.438 (QoQ -0.372 step-down), Amazon -0.485, Dell -0.269, Tesla -0.155.
