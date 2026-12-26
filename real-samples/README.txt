REAL SAMPLES FOR CHECKING TRIMTAB

Everything for trying the app is in this one folder. All of it is real, public data.
Files with the same number belong together.


HOW TO CHECK A TABLE

1. Start the app with START.bat and sign in as an admin or a user.
2. Drop the table on the orange area of the start page. The table is the file WITHOUT "new-rows".
3. Compare "What should TabPFN predict?" with the list below.
4. Click "Find the smallest table" and wait. Without a graphics card this takes some minutes.
5. Open "Predictions", then "New file", and choose the "new-rows" file with the same number.
   Its last column holds the right answers. The app doesn't use that column, so you can compare.


THE TABLES

No  File                    Rows    Columns  Predicts   Answers                      What is special
1   kidney-disease-india    380     25       class      ckd, notckd                  10% of the cells are empty
2   raisins                 880     8        Class      Kecimen, Besni               only numbers
3   spine                   290     7        class      Spondylolisthesis, Normal,   three answers
                                                        Hernia
4   thyroid-cancer-return   363     17       Recurred   No, Yes                      mostly words
5   online-shoppers         12,310  18       Revenue    False, True                  many rows, the app uses 1,000

"Columns" includes the column to predict. Every new-rows file has 20 rows.

1 is the table of the demo video and was tried in the app from start to end. You should see about this:
  - 12 of 24 columns are enough
  - 76 of 76 answers are right, and 78% of the reasons stay the same
  - Cuts tried: 6 columns goes too far, because only 66% of the reasons stay the same
  - New file: all 20 answers are right (13 ckd, 7 notckd)
  - Real patients to type in by hand: 1-kidney-patients-to-type-in.txt

2 to 5 can be read by the app, but no search was run with them yet.
In 4 and 5, one of the 20 new rows also occurs in the table, because the source repeats some rows.


FILES THE APP MUST REFUSE

6   refused-lung-cancer-32-rows.csv   "The table has 32 rows. It needs at least 60."
7   refused-warts-excel-file.xlsx     "This isn't a CSV file. In Excel, use Save As and choose CSV."
                                      Drag this one onto the orange area. The file window hides Excel files.


WHERE THEY COME FROM

UCI Machine Learning Repository, licence CC BY 4.0: free to use and share if the source is named.

1   Chronic kidney disease, Tamil Nadu   https://doi.org/10.24432/C5G020
2   Raisins, Turkey                      https://doi.org/10.24432/C5660T
3   Vertebral column                     https://doi.org/10.24432/C5K89B
4   Thyroid cancer recurrence            https://doi.org/10.24432/C5632J
5   Online shoppers                      https://doi.org/10.24432/C5F88Q
6   Lung cancer                          https://doi.org/10.24432/C57596
7   Cryotherapy                          https://doi.org/10.24432/C5FC7C

The new rows were taken out of the tables. What else was changed is listed in test-datasets/README.md.
That folder holds 60 real tables, 5 for each of 12 cases, if you need more.
