# Pilot test: does cutting the data change TabPFN's reasons?

Run on 22 December 2026 on a laptop without a GPU.

## Question

TabPFN and SHAP get slow as a table grows, so it is tempting to cut rows or columns. Accuracy can tell us whether the *predictions* survive the cut. This test asks whether the *reasons* (the SHAP explanations) survive it too.

## Result

Each cut is compared with the explanation from the full data. The first line is the control: nothing is cut and only the model's random seed changes, so it shows how much the reasons move by chance.

| What was cut | AUC change: diabetes | AUC change: German credit | Time to explain | Same top 3 reasons: diabetes | Same top 3 reasons: German credit |
|---|---|---|---|---|---|
| Nothing (control) | +0.004 | -0.005 | about the same | 96% | 89% |
| Half the columns | -0.007 | -0.006 | 71 to 74% less | 85% | 86% |
| Half the rows, first draw | -0.007 | -0.020 | 25 to 28% less | 83% | 69% |
| Half the rows, second draw | -0.002 | -0.012 | 24 to 25% less | 77% | 58% |
| Three quarters of the rows | -0.034 | -0.049 | 34 to 37% less | 73% | 67% |
| Half of both | -0.013 | -0.015 | 78% less | 85% | 61% |

- Cutting half the rows or half the columns moved AUC by 0.02 or less, but the reasons changed more than chance explains. For every cut on both datasets, the 95% interval for the drop in rank agreement against the control excludes zero.
- Cutting columns saved far more time than cutting rows, and disturbed the top reasons less.
- Two SHAP runs on the same prediction agreed on the top reason only 68% of the time (diabetes, 8 samples per run) and 63% (German credit, 6 samples per run). Agreement varied a lot between predictions and rose as more samples were used.

"Time to explain" is processor time for the same number of SHAP samples.

## Limits

- Only 28 predictions on two datasets. This shows the effect exists, not how large it is in general.
- TabPFN v2 with 2 ensemble members (the default is 4) and few SHAP samples, to suit a slow PC.
- The rank-agreement score is harsher on column cuts, because removed columns count as zero. Use the top 3 figures for those.

## Closest published work

Found with a few searches on 22 December 2026. This is not a full literature review.

| Work | What it already covers |
|---|---|
| [Hollmann et al., Nature 2025](https://doi.org/10.1038/s41586-024-08328-6) | The base paper. Uses SHAP on TabPFN, compared by eye on one dataset |
| [Hwang et al., NeurIPS 2026](https://arxiv.org/abs/2601.12654) | SHAP reasons change between repeated runs, and how to measure it |
| [Feuer et al., 2023](https://arxiv.org/abs/2311.10609) | Cutting rows and features for an earlier TabPFN |
| [Abdullah, 2026](https://arxiv.org/abs/2607.26628) | Fewer rows make TabPFN's predictions less stable. The abstract does not mention explanations |
| [Demirkiran, preprint, November 2026](https://www.researchsquare.com/article/rs-11112632/v1) | The choice of training rows is the main reason TabPFN's SHAP values shift. Does not cut data to save time |
| [core-tab-pilot, GitHub](https://github.com/tran-minh-thai/core-tab-pilot) | An early project measuring the same shift when rows are resampled |
| [PLOS One, 2025](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0328634) | Plain TabPFN + SHAP on student results |

Not found: work that uses the stability of the reasons to decide **how much** data can be cut.

## Files

- `pilot.py`: the test
- `summary.py`: the comparison with the control
- `check_against_shap.py`: compares this SHAP calculation with the official `shap` library (correlation 0.9997 on one prediction)
- `results/`: the raw numbers behind the table

## Running it again

Tested with Python 3.12, tabpfn 10.5.0, torch 2.16.0, shap 0.54.1 and scikit-learn 1.10.0. The script uses the open TabPFN v2 weights, which need no login.

```powershell
python pilot.py new-results diabetes 16 16 2
python pilot.py new-results credit-g 12 12 2
python summary.py new-results diabetes
```

The numbers after the dataset are: predictions to explain, SHAP samples per prediction, ensemble members.
