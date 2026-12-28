# SmartRobor AI evaluation on 22 December 2026

## Executive findings

The service can screen simulated business costs against a user's resources and describe recorded competition. The evidence does not support forecasting startup success. Even the strongest average geographic discrimination came from operating characteristics unavailable at launch. Profitability prediction remains unavailable.

## Reproduction and geographic transfer

The original 80% training subset comprised 1,168 of 1,460 interviews after exclusions. Refit cloned pipelines with seed 42 and five stratified folds. The new analysis uses all 1,515 interviews with known profit status and imputes unknown experience inside folds. Differences across cohorts cannot be attributed to algorithm changes alone.

| Experiment | Random accuracy | Random ROC-AUC | Mean held-out city ROC-AUC |
|---|---:|---:|---:|
| Legacy logistic | 82.36% | 0.8301 | — |
| Legacy decision tree | 82.10% | 0.8264 | — |
| Legacy random forest | 82.36% | 0.8270 | — |
| Legacy XGBoost rerun | 82.36% | 0.8360 | — |
| Legacy improved logistic | 82.28% | 0.8694 | 0.4522 |
| A city only, logistic | 82.57% | 0.8304 | 0.5000 |
| D operations and city, logistic | 86.60% | 0.8837 | 0.5091 |
| F operations without city, logistic | 70.10% | 0.7403 | 0.5708 |

Legacy XGBoost originally reported 0.836111. This machine produced 0.835963 with two threads. Raw input checks at one, two and four threads yielded 0.835552, 0.835963 and 0.835675. Thread sensitivity is observable but the original discrepancy remains unresolved. The original 166-cell KMeans silhouette reproduced at 0.207038.

D XGBoost led random discrimination at 0.9190 but averaged 0.5296 geographically. Across 51 experiment and model combinations F logistic had the highest observed equal-city average at 0.5708. Its city AUCs were 0.5504, 0.5133, 0.5711 and 0.6486. At 0.5 it classified 300 of 302 Siem Reap non-profit responses as profitable. Mean city balanced accuracy was only 0.5157. A high random score can largely reflect city prevalence. These are exploratory repeated comparisons with no fresh final test.

![Held-out city comparison for D](../../reports/v2/geography.png)

## Screening and finance

The simulated café needs USD 3,780 including three fixed-cost months, leaving USD 220 after a USD 1,000 reserve on USD 5,000. The separate hypothetical financial test uses monthly sales of USD 2,000, a 55% contribution margin, USD 560 fixed costs and USD 40 tax plus interest. Monthly net equals USD 500. In recommendation mode sales are unknown and net is null.

At the reference point the index returned 30, 111, 373 and 499 café records within 500, 1,000, 3,000 and 5,000 meters. Recorded counts have no verified conversion to demand. With only café preferred, the configured index puts café first at 21.25 points versus 16.04 for fast food. Budget alone reverses that order. This demonstrates weight sensitivity. It cannot establish recommendation quality.

![Simulated preference sensitivity](../../reports/v2/sensitivity.png)

## Functional evaluation

The original project had zero discovered tests. The end-to-end run passed 88 tests. Expanded coverage including every province interior brought the final suite to 123 of 123 (100%). All 12 versioned routes returned expected HTTP 200 statuses over loopback, including unavailable prediction. See ../reports/v2/tests.xml and reproduction.log.

For 200 warm sequential TestClient requests at one repeated location, mean was 5.02 ms, median 4.67 ms, P95 7.30 ms and P99 9.66 ms. Process RSS was 185.05 MiB. Reading three CSVs took 22.48 ms and importing the service including data took 1,427.75 ms after benchmark dependencies loaded. Prediction timing is undefined. No independent ranking labels were used. There is no estimate of user satisfaction or relevance accuracy.

## សេចក្តីសង្ខេប

ការសិក្សាប្រើចម្លើយពីអាជីវកម្មចំនួន ១,៥១៥ ដែលបានរាយការណ៍លទ្ធផលចំណេញ ឬខាត ឬស្មើដើមក្នុងខែមុន។ ម៉ូដែលចាស់ដែលបានកែលម្អទទួលបាន ROC-AUC ០.៨៦៩៤ ពេលបែងចែកទិន្នន័យដោយចៃដន្យ ប៉ុន្តែបានត្រឹម ០.៤៥២២ ពេលទុកទីក្រុងមួយសម្រាប់តេស្តម្តងៗ។ ម៉ូដែលថ្មីដែលមានមធ្យមភាគល្អបំផុតតាមទីក្រុងបាន ០.៥៧០៨ ហើយត្រូវការទិន្នន័យក្រោយពេលចាប់ផ្តើមអាជីវកម្ម។ ដូច្នេះមុខងារព្យាករណ៍ប្រាក់ចំណេញនៅមិនទាន់បើកប្រើទេ។

ប្រព័ន្ធអាចប្រៀបធៀបទុន ថ្លៃជួល ទំហំទីតាំង និងចំណូលចិត្ត។ តម្លៃចំណាយជាទិន្នន័យសន្មត។ ពិន្ទុបង្ហាញភាពសមស្របតាមលក្ខខណ្ឌដែលបានផ្តល់។ សូមផ្ទៀងផ្ទាត់ចំណាយ និងតម្រូវការអតិថិជននៅទីតាំងផ្ទាល់ មុនពេលសម្រេចចិត្ត។