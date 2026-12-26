# Test datasets

60 files with real, public data: 5 for each of the 12 cases that TrimTab treats differently. Only [kidney-disease-india.csv](04-empty-cells/kidney-disease-india.csv) and its [new rows](12-new-rows/kidney-disease-india-new-rows.csv) have been tried in the app from start to end.

To use one, sign in, drop the file on the start page, choose the column to predict from the lists below, and start the search.

## 1. Two answers

The simplest case: one question with two answers, and mostly numbers.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [blood-donors.csv](01-two-answers/blood-donors.csv) | Blood donors in Taiwan: did they give blood again? | 748 × 5 | `Donated_Blood`: No (570), Yes (178) | [UCI 176](https://doi.org/10.24432/C5GS39) |
| [raisins.csv](01-two-answers/raisins.csv) | Two kinds of raisin from Turkey, measured on photos | 880 × 8 | `Class`: Kecimen (442), Besni (438) | [UCI 850](https://doi.org/10.24432/C5660T) |
| [banknotes.csv](01-two-answers/banknotes.csv) | Genuine and forged banknotes, measured on photos. The source doesn't say which of 0 and 1 is forged | 1,372 × 5 | `class`: 0 (762), 1 (610) | [UCI 267](https://doi.org/10.24432/C55P57) |
| [heart-failure.csv](01-two-answers/heart-failure.csv) | Patients with a weak heart: did they die during the study? | 299 × 13 | `death_event`: No (203), Yes (96) | [UCI 519](https://doi.org/10.24432/C5Z89R) |
| [liver-patients-india.csv](01-two-answers/liver-patients-india.csv) | Blood tests from Andhra Pradesh: liver disease or not? | 583 × 11 | `Selector`: Liver patient (416), No liver disease (167) | [UCI 225](https://doi.org/10.24432/C5D02C) |

## 2. Three to ten answers

The app allows 10 answers at most.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [spine.csv](02-three-to-ten-answers/spine.csv) | Shape of the lower spine: healthy or one of two illnesses | 310 × 7 | `class`: Spondylolisthesis (150), Normal (100), Hernia (60) | [UCI 212](https://doi.org/10.24432/C5K89B) |
| [maternal-health.csv](02-three-to-ten-answers/maternal-health.csv) | Pregnant women in Bangladesh: how high is the risk? 842 of the rows occur more than once, so its scores look better than they are | 994 × 7 | `RiskLevel`: low risk (398), mid risk (326), high risk (270) | [UCI 863](https://doi.org/10.24432/C5DP5D) |
| [vehicles.csv](02-three-to-ten-answers/vehicles.csv) | Outlines of four vehicles, seen by a camera | 845 × 19 | `class`: saab (217), bus (217), opel (212), van (199) | [UCI 149](https://doi.org/10.24432/C5HG6N) |
| [beans.csv](02-three-to-ten-answers/beans.csv) | Seven kinds of dry bean from Turkey, measured on photos | 13,611 × 17 | `Class`: 7 answers | [UCI 602](https://doi.org/10.24432/C50S4B) |
| [handwritten-digits.csv](02-three-to-ten-answers/handwritten-digits.csv) | The digits 0 to 9, written with a pen on a tablet | 10,992 × 17 | `Class`: 10 answers | [UCI 81](https://doi.org/10.24432/C5MG6K) |

## 3. Columns with words

Most columns hold words instead of numbers.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [breast-cancer-return.csv](03-words/breast-cancer-return.csv) | Breast cancer patients: did the cancer come back? | 286 × 10 | `Class`: no-recurrence-events (201), recurrence-events (85) | [UCI 14](https://doi.org/10.24432/C51P4M) |
| [diabetes-signs.csv](03-words/diabetes-signs.csv) | Signs such as thirst and weakness, asked in a hospital in Bangladesh: diabetes or not? | 520 × 17 | `class`: Positive (320), Negative (200) | [UCI 529](https://doi.org/10.24432/C5VG8H) |
| [thyroid-cancer-return.csv](03-words/thyroid-cancer-return.csv) | Thyroid cancer patients: did the cancer come back? | 363 × 17 | `Recurred`: No (262), Yes (101) | [UCI 915](https://doi.org/10.24432/C5632J) |
| [entrance-exam-india.csv](03-words/entrance-exam-india.csv) | Medical entrance exam in Assam: how good was the result? | 666 × 12 | `Performance`: Good (210), Vg (198), Average (157), Excellent (101) | [UCI 582](https://doi.org/10.24432/C58D0H) |
| [votes.csv](03-words/votes.csv) | 16 votes of each member of the US House in 1984: which party? | 435 × 17 | `Class`: democrat (267), republican (168) | [UCI 105](https://doi.org/10.24432/C5C01P) |

## 4. Empty cells

Values are missing in many places.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [kidney-disease-india.csv](04-empty-cells/kidney-disease-india.csv) | Blood and urine tests from a hospital in Tamil Nadu: kidney disease (ckd) or not? 10% of the cells are empty | 380 × 25 | `class`: ckd (237), notckd (143) | [UCI 336](https://doi.org/10.24432/C5G020) |
| [hepatitis.csv](04-empty-cells/hepatitis.csv) | Hepatitis patients: did they live? 5% of the cells are empty | 155 × 20 | `Class`: Lived (123), Died (32) | [UCI 46](https://doi.org/10.24432/C5Q59J) |
| [mammograms.csv](04-empty-cells/mammograms.csv) | Lumps on breast X-rays: harmless or cancer? 3% of the cells are empty | 961 × 6 | `Severity`: Benign (516), Malignant (445) | [UCI 161](https://doi.org/10.24432/C53K6Z) |
| [sick-horses.csv](04-empty-cells/sick-horses.csv) | Horses with belly pain: was it a case for surgery? 19% of the cells are empty | 368 × 28 | `surgical_lesion`: Yes (232), No (136) | [UCI 47](https://doi.org/10.24432/C58W23) |
| [liver-cirrhosis.csv](04-empty-cells/liver-cirrhosis.csv) | Patients with a liver disease: C = alive when last seen, CL = got a new liver, D = died. 12% of the cells are empty | 418 × 20 | `Status`: C (232), D (161), CL (25) | [UCI 878](https://doi.org/10.24432/C5R02G) |

## 5. Columns that can't teach anything

Labels, or the same value in every row. The app should cross these columns out by itself.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [penguins.csv](05-useless-columns/penguins.csv) | Three kinds of penguin in Antarctica. Useless: `Region`, `Stage`, `Individual ID` | 344 × 17 | `Species`: Adelie Penguin (Pygoscelis adeliae) (152), Gentoo penguin (Pygoscelis papua) (124), Chinstrap penguin (Pygoscelis antarctica) (68) | [Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/) |
| [cars.csv](05-useless-columns/cars.csv) | Cars from 1970 to 1982: where were they made? Useless: `car_name` | 398 × 9 | `origin`: USA (249), Japan (79), Europe (70) | [UCI 9](https://doi.org/10.24432/C5859H) |
| [parkinsons-voices.csv](05-useless-columns/parkinsons-voices.csv) | Voice recordings: healthy or Parkinson's disease? Useless: `name` | 195 × 24 | `status`: Parkinson's (147), Healthy (48) | [UCI 174](https://doi.org/10.24432/C59C74) |
| [outdoor-pictures.csv](05-useless-columns/outdoor-pictures.csv) | Small pieces of outdoor photos: sky, grass, brick and so on. Useless: `region-pixel-count` | 210 × 20 | `class`: 7 answers | [UCI 50](https://doi.org/10.24432/C5GP4N) |
| [room-occupancy.csv](05-useless-columns/room-occupancy.csv) | Light, warmth and air in an office: is anybody there? Useless: `date` | 20,560 × 8 | `Occupancy`: Empty (15,810), Occupied (4,750) | [UCI 357](https://doi.org/10.24432/C5X01N) |

## 6. Many rows

More rows than the app uses. Without a graphics card it learns from 1,000 of them.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [income.csv](06-many-rows/income.csv) | US census of 1994: does this person earn more than 50,000 dollars a year? | 48,842 × 15 | `income`: <=50K (37,155), >50K (11,687) | [UCI 2](https://doi.org/10.24432/C5XW20) |
| [bank-customers.csv](06-many-rows/bank-customers.csv) | Phone calls of a bank in Portugal: did the customer open a deposit? | 45,211 × 17 | `y`: no (39,922), yes (5,289) | [UCI 222](https://doi.org/10.24432/C5K306) |
| [online-shoppers.csv](06-many-rows/online-shoppers.csv) | Visits to an online shop: did the visitor buy something? | 12,310 × 18 | `Revenue`: FALSE (10,406), TRUE (1,904) | [UCI 468](https://doi.org/10.24432/C5F88Q) |
| [pulsars.csv](06-many-rows/pulsars.csv) | Signals from a radio telescope: a pulsar star or only noise? | 17,898 × 9 | `class`: Noise (16,259), Pulsar (1,639) | [UCI 372](https://doi.org/10.24432/C5DK6R) |
| [credit-cards.csv](06-many-rows/credit-cards.csv) | Credit cards in Taiwan: was the next payment missed? | 30,000 × 25 | `Next payment missed`: No (23,364), Yes (6,636) | [UCI 350](https://doi.org/10.24432/C55S3H) |

## 7. Many columns

More columns than the app uses. Without a graphics card it takes the 30 most useful ones.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [sonar.csv](07-many-columns/sonar.csv) | Sonar echoes under water: a mine or a rock? | 208 × 61 | `class`: Mine (111), Rock (97) | [UCI 151](https://doi.org/10.24432/C5T01Q) |
| [spam.csv](07-many-columns/spam.csv) | Words and signs in e-mails: spam or not? | 4,601 × 58 | `Class`: Not spam (2,788), Spam (1,813) | [UCI 94](https://doi.org/10.24432/C53G6X) |
| [radar.csv](07-many-columns/radar.csv) | Radar echoes from the upper air: a good or a bad signal? | 351 × 35 | `Class`: Good (225), Bad (126) | [UCI 52](https://doi.org/10.24432/C5W01B) |
| [skin-diseases.csv](07-many-columns/skin-diseases.csv) | Six skin diseases that look alike | 366 × 35 | `class`: 6 answers | [UCI 33](https://doi.org/10.24432/C5FK5P) |
| [student-dropout.csv](07-many-columns/student-dropout.csv) | Students in Portugal: finished, still studying or gave up? | 4,424 × 37 | `Target`: Graduate (2,209), Dropout (1,421), Enrolled (794) | [UCI 697](https://doi.org/10.24432/C5MC89) |

## 8. Rare answers

One answer is much rarer than the others.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [lung-surgery.csv](08-rare-answers/lung-surgery.csv) | Lung cancer patients in Poland: did they die within a year of the surgery? | 470 × 17 | `Died within a year`: No (400), Yes (70) | [UCI 277](https://doi.org/10.24432/C5Z60N) |
| [heart-disease.csv](08-rare-answers/heart-disease.csv) | Heart patients in Cleveland: 0 = healthy, 1 to 4 = heart disease | 303 × 14 | `num`: 0 (164), 1 (55), 2 (36), 3 (35), 4 (13) | [UCI 45](https://doi.org/10.24432/C52P4X) |
| [page-blocks.csv](08-rare-answers/page-blocks.csv) | Parts of printed pages: 1 = text, 2 to 5 = lines, pictures and drawings | 5,473 × 11 | `class`: 1 (4,913), 2 (329), 3 (28), 4 (88), 5 (115) | [UCI 78](https://doi.org/10.24432/C5J590) |
| [cervical-cancer.csv](08-rare-answers/cervical-cancer.csv) | Women in a hospital in Caracas: did the biopsy find cancer? Cross out `Hinselmann`, `Schiller` and `Citology`, they are results of other tests | 858 × 36 | `Biopsy`: No (803), Yes (55) | [UCI 383](https://doi.org/10.24432/C5Z310) |
| [mine-tremors.csv](08-rare-answers/mine-tremors.csv) | A coal mine in Poland: is a strong tremor coming in the next shift? | 2,584 × 19 | `class`: Not hazardous (2,414), Hazardous (170) | [UCI 266](https://doi.org/10.24432/C5W902) |

## 9. Few rows

Close to the smallest size the app takes, which is 60 rows.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [cervical-cancer-habits.csv](09-few-rows/cervical-cancer-habits.csv) | Answers of 72 women about their health habits: cervical cancer or not? | 72 × 20 | `ca_cervix`: No (51), Yes (21) | [UCI 537](https://doi.org/10.24432/C5402W) |
| [breast-cancer-blood-test.csv](09-few-rows/breast-cancer-blood-test.csv) | Blood tests in Portugal: healthy or breast cancer? | 116 × 10 | `Classification`: Patient (64), Healthy (52) | [UCI 451](https://doi.org/10.24432/C52P59) |
| [happy-city.csv](09-few-rows/happy-city.csv) | People rate their town in the USA: are they happy there? | 143 × 7 | `Happiness`: Happy (77), Unhappy (66) | [UCI 479](https://doi.org/10.24432/C5PW36) |
| [iris.csv](09-few-rows/iris.csv) | Three kinds of iris flower, the best-known table of all | 150 × 5 | `class`: Iris-setosa (50), Iris-versicolor (50), Iris-virginica (50) | [UCI 53](https://doi.org/10.24432/C56C76) |
| [teaching-assistants.csv](09-few-rows/teaching-assistants.csv) | Teaching assistants at a US university: how good was their teaching? | 151 × 6 | `teaching`: High (52), Medium (50), Low (49) | [UCI 100](https://doi.org/10.24432/C55P6M) |

## 10. Other ways of writing a file

The columns aren't separated by commas, or the text has special signs.

| File | What it is about | Rows × columns | Column to predict | Source |
|---|---|---|---|---|
| [red-wine.csv](10-other-file-styles/red-wine.csv) | Portuguese red wines, quality 3 to 8. **Semicolons** between the columns | 1,599 × 12 | `quality`: 6 answers | [UCI 186](https://doi.org/10.24432/C56S3T) |
| [students.csv](10-other-file-styles/students.csv) | Pupils in Portugal: do they want higher education? **Semicolons and quotation marks** | 649 × 33 | `higher`: yes (580), no (69) | [UCI 320](https://doi.org/10.24432/C5TG7T) |
| [seeds.csv](10-other-file-styles/seeds.csv) | Three kinds of wheat, measured with X-rays. **Tabs** between the columns | 210 × 8 | `variety`: 1 (70), 2 (70), 3 (70) | [UCI 236](https://doi.org/10.24432/C5H30K) |
| [seoul-bikes.csv](10-other-file-styles/seoul-bikes.csv) | Rental bikes in Seoul: which season is it? **Signs such as °C** in an old Windows format. Cross out `Date`, it gives the answer away | 8,760 × 14 | `Seasons`: Spring (2,208), Summer (2,208), Autumn (2,184), Winter (2,160) | [UCI 560](https://doi.org/10.24432/C5F62R) |
| [knowledge.csv](10-other-file-styles/knowledge.csv) | How much do students know about a subject? **Semicolons, and commas inside numbers** (0,25) | 403 × 6 | `UNS`: Low (129), Middle (122), High (102), Very low (50) | [UCI 257](https://doi.org/10.24432/C5231X) |

## 11. Files the app must refuse

Each has another problem. The app should say what is wrong.

| File | What it is about | Why it must be refused | Source |
|---|---|---|---|
| [lung-cancer-32-rows.csv](11-must-be-refused/lung-cancer-32-rows.csv) | Lung cancer patients | Only 32 rows. The app needs at least 60 | [UCI 62](https://doi.org/10.24432/C57596) |
| [concrete-amounts.csv](11-must-be-refused/concrete-amounts.csv) | How strong is this concrete? | Every column is an amount. The app predicts groups | [UCI 165](https://doi.org/10.24432/C5PK67) |
| [yeast-group-of-5.csv](11-must-be-refused/yeast-group-of-5.csv) | Where a protein sits in a yeast cell | In `localization_site`, the group ERL has 5 rows. Every group needs at least 10. The message comes when the search starts | [UCI 110](https://doi.org/10.24432/C5KG68) |
| [survival-no-column-names.csv](11-must-be-refused/survival-no-column-names.csv) | Patients after breast cancer surgery | The first line is already data, the column names are missing | [UCI 43](https://doi.org/10.24432/C5XK51) |
| [warts-excel-file.xlsx](11-must-be-refused/warts-excel-file.xlsx) | Treatment of warts with cold | An Excel file, not a CSV file | [UCI 429](https://doi.org/10.24432/C5FC7C) |

## 12. New rows to predict

For the page **Predictions**, **New file**, after a search with the table each file belongs to. The 20 rows were taken out of that table. Because some sources repeat rows, 17 of the 20 for maternal-health, 1 for thyroid-cancer-return and 1 for online-shoppers still have an identical twin in it. The last column holds the right answer: the app doesn't use it, so you can compare.

| File | Belongs to | Rows | Right answer |
|---|---|---|---|
| [raisins-new-rows.csv](12-new-rows/raisins-new-rows.csv) | [raisins.csv](01-two-answers/raisins.csv) | 20 | `Class` |
| [maternal-health-new-rows.csv](12-new-rows/maternal-health-new-rows.csv) | [maternal-health.csv](02-three-to-ten-answers/maternal-health.csv) | 20 | `RiskLevel` |
| [thyroid-cancer-return-new-rows.csv](12-new-rows/thyroid-cancer-return-new-rows.csv) | [thyroid-cancer-return.csv](03-words/thyroid-cancer-return.csv) | 20 | `Recurred` |
| [kidney-disease-india-new-rows.csv](12-new-rows/kidney-disease-india-new-rows.csv) | [kidney-disease-india.csv](04-empty-cells/kidney-disease-india.csv) | 20 | `class` |
| [online-shoppers-new-rows.csv](12-new-rows/online-shoppers-new-rows.csv) | [online-shoppers.csv](06-many-rows/online-shoppers.csv) | 20 | `Revenue` |

## What was changed

The values are as the source gives them. Only this was changed:

- Codes for an answer became words, such as 1 = Yes, where the source explains them. In `cars.csv` the makers show which code is which.
- Column names that were only codes (`X1`, `PRE4`) became the names from the source.
- Markers for a missing value (`NaN`, `NA`, `?`) became empty cells, and stray spaces were removed.
- `vehicles.csv`: one broken line left out. `room-occupancy.csv`: two repeated header lines left out. `parkinsons-voices.csv`: two repeated column names put right. `income.csv`: a stray full stop after some answers removed.
- `seeds.csv` and `teaching-assistants.csv` got their column names from the source's description. `knowledge.csv` was saved with semicolons and commas inside numbers for this test.
- 20 rows of each of five tables were moved to folder 12.

## Where they come from

The [UCI Machine Learning Repository](https://archive.ics.uci.edu), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): they may be used and shared if the source is named. Each link leads to the authors and to the text for citing. The penguins are from the palmerpenguins package, licence CC0.
