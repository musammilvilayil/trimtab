# TrimTab

Upload a table, and TrimTab finds out how much of it TabPFN really needs. It cuts columns and rows until the *reasons* behind the predictions start to change, not just their accuracy. Then it explains every prediction and says how far each explanation can be trusted.

**The research question:** how far can a table be cut to make TabPFN faster before its reasons change?

## Start

On Windows, double-click `setup.bat`. It installs everything, tries TabPFN out, and starts the app in your browser. The computer needs no Python or Node.js beforehand, only about 3 GB of space and an internet connection.

After that, double-click `START.bat` to start the app. It then works without internet. Run `setup.bat` again after an update, or if it was interrupted. Finished steps are skipped.

To run the two parts separately while developing, with Python 3.12 and Node.js 22.22 or newer:

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --port 8020
```

```powershell
cd frontend
npm install
npm run dev
```

Then open http://localhost:5180.

## What it does

1. **Set up.** Upload a CSV file or pick an example, choose what to predict (2 to 10 groups), and cross out columns that shouldn't be used.
2. **Result.** The app looks for the smallest version of the table that keeps the ranking, the right answers and the reasons. It also shows which columns matter most, every cut it tried, and how TabPFN compares with logistic regression, a random forest and gradient boosting.
3. **Predictions.** See predictions for test rows, a new file, or a row typed in by hand. Each comes with its reasons, how sure TabPFN is, and how settled the reasons are.

Results can be downloaded as JSON or CSV, or printed to PDF.

## People and roles

The first time the app opens, you make the admin account. The admin then adds the other people on the People page and gives each of them a role.

| | Admin | User, for students | Viewer, for teachers and examiners |
|---|---|---|---|
| See results and reasons | every table | their own tables | tables shared with them |
| Try predictions, also with their own values | yes | yes | yes |
| Add, search, share and delete tables | every table | their own tables | no |
| Add people, change roles, give new passwords | yes | no | no |

- To show a table to a viewer, click **Share** next to it on the first page.
- Tables from before there were accounts belong to the first admin. When someone is removed, their tables go to the admin who removed them.
- You are signed out after 12 hours, when you close the browser, or when your password is changed. After five wrong passwords, a name has to wait a minute.
- **Forgot a password?** An admin gives you a new one on the People page. If no admin can sign in any more, double-click `new-password.bat` on the computer that runs the app.

The server checks every request against these rules, in `backend/app/people.py`. The pages only leave out what someone can't use anyway. Passwords are stored as salted scrypt hashes.

## How the cutting works

The table is split into 60% to learn from, 20% to judge the cuts on and 20% for the final scores.

1. Explain a few predictions with the whole table. These are the reasons to keep.
2. Run TabPFN again with nothing cut and another random seed. This shows how much the results vary anyway.
3. Cut to 75%, 50% and 25% of the columns, least useful first. The ranking uses mutual information on the learning rows only.
4. After each cut, compare the ranking (AUC), the answers (F1) and the reasons with the whole table. Stop at the first cut that goes too far.
5. With the columns that are left, try 50% and 25% of the rows in the same way.

A cut goes too far when, beyond that usual variation, one of these happens:

- the AUC falls by more than 0.01, so likely cases are no longer ranked above unlikely ones as well as before
- the F1 falls by more than 0.03, so the answers themselves get worse
- the reasons change by more than 10 points

"Beyond the usual variation" means below the lower of the two runs with the whole table. All three limits can be changed.

**Why both AUC and F1.** The AUC only looks at the order of the chances. On German credit, half the rows keep the AUC, but TabPFN then calls hardly anyone "Bad", and the F1 falls from 0.66 to 0.52. The F1 gets a wider limit because it moves in steps: with 35 rows, one more wrong answer already costs about 0.03. Running the whole table with five seeds moved it by up to 0.04.

**Same reasons.** The three largest SHAP values of two explanations are compared. A reason stays the same if the same column pushes in the same direction. Larger reasons count for more, so two tiny ones that swap places hardly matter. The plain top-3 overlap is in the JSON as `same_top`.

**Same luck.** Every version is explained with the same background rows and the same column orders. Differences then come from the cut and not from sampling.

## How settled a reason is

SHAP values are averages over random samples. The app keeps every sample, splits them in two at random 200 times, and measures how well the halves agree. That is the agreement between two separate runs of half the size, with no extra calls to TabPFN.

- **Settled:** at least 90% agreement
- **Partly settled:** 75% to 90%
- **Not settled:** below 75%

An explanation starts with 16 samples and doubles up to 64 until it settles. If it doesn't, it is still shown, with a warning. Confidence and stability are always shown separately: TabPFN can be very sure of an answer while its reasons are shaky.

## Limits

- The app only answers on the computer it runs on, so people take turns there. Before you open it to a network, put HTTPS in front of it, because passwords would otherwise travel unprotected.
- Without a GPU, TabPFN learns from at most 1,000 rows and 30 columns, so for larger tables "whole table" means that many. With a GPU the limits are 10,000 rows and 500 columns. `XTAB_CPU_ROWS` and `XTAB_CPU_COLUMNS` change the first two. `setup.bat` installs PyTorch for the processor, so for an NVIDIA GPU install the CUDA version from [pytorch.org](https://pytorch.org/get-started/locally/) into the same Python environment.
- A quick look judges the reasons on 8 predictions. That is enough to try the app, not to publish. Use Thorough on a GPU for results in a paper.
- Stopping as soon as an explanation looks settled makes its score slightly too high. In a simulation the app said 95% where a real second run gave 92%.
- The usual variation comes from a single extra run, so on small tables it is partly luck too. With 90 rows, running the whole table twice gave an AUC of 0.925 and 0.900.
- The thresholds (0.01, 0.03, 10 points, 75% and 90%) are choices, not findings. A paper should show what happens when they change.
- SHAP values treat columns as if they could change independently, which is a known weakness when columns are closely related.

## Tests

```powershell
cd backend
python -m pytest
```

They check the SHAP values against the exact formula, the stability score against real second runs, the cutting rule, what each role may do, and the whole workflow through the web service. They use a small stand-in model, so they need no download.

## Where things are

| Folder | What is in it |
|---|---|
| `backend/app/cutting.py` | the method: which cuts to try and when to stop |
| `backend/app/reasons.py` | SHAP samples, agreement and stability |
| `backend/app/explaining.py` | explanations for single predictions |
| `backend/app/comparison.py` | scores and the other models |
| `backend/app/people.py` | accounts, passwords, roles, and who may see which table |
| `backend/app/accounts.py` | signing in, and the People page's part of the web service |
| `backend/app/main.py` | the rest of the web service |
| `frontend/src/pages` | the pages |
| `docs` | a one-page abstract and a demo video |
| `test-datasets` | 60 real tables for testing, 5 for each case, with a list of what they are and where they come from |
| `setup.ps1` | what `setup.bat` installs, step by step |
| `pilot` | the first experiment, with related papers |

Uploaded tables, results, accounts and weights are kept in `.explainable-tabpfn` in your user folder, not in the project. The folder still has the app's earlier name.

## Credits

Built with PriorLabs-TabPFN. The app uses the TabPFN v2 weights, under the [Prior Labs License](https://huggingface.co/Prior-Labs/TabPFN-v2-clf/blob/main/LICENSE.txt). It is Apache 2.0 plus a duty to show that line wherever the app is shared, so keep it in the footer. Newer TabPFN weights don't allow commercial use.

- Base paper: Hollmann et al., [Accurate predictions on small data with a tabular foundation model](https://doi.org/10.1038/s41586-024-08328-6), Nature, 2025
- Example tables: [Pima Indians Diabetes](https://www.openml.org/d/37) and [German Credit](https://www.openml.org/d/31) from OpenML, Breast Cancer Wisconsin and Wine from scikit-learn (UCI). Column names were made readable.
- Font: Familjen Grotesk, SIL Open Font License
