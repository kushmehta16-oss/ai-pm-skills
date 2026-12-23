---
name: kaggle-dataset-explorer
description: Download a public Kaggle dataset, profile its quality and suggest product questions it can answer. Use to prototype an analysis, dashboard or AI feature when you have no data of your own yet.
---

# Kaggle dataset explorer

## Setup
1. `pip install -r scripts/requirements.txt`
2. Create an API token in your Kaggle account settings and follow the instructions shown there to save it. Keep it out of the repo.

## Steps
1. Write the product question first, then look for data: `kaggle datasets list -s "customer churn"`
2. Open the dataset page. Check the licence, where the data came from and when it was last updated. Many Kaggle datasets are synthetic.
3. Download and profile it, using the `owner/name` part of its address:
   ```bash
   python scripts/explore.py owner/dataset-name --out data
   ```
   To profile CSV files you already have: `python scripts/explore.py --local path/to/folder`
4. Read the profile before analysing. Deal with missing values, duplicates and ID columns.
5. Suggest three product questions the data can answer, and one that it looks like it can answer but can't.
6. Answer the chosen question in code, with one chart.

## Output
A quality profile for each CSV, the questions, and the answer with its limits. See [examples/output.md](examples/output.md).

## Limits
- Never commit the token or the downloaded data.
- Do not present a public dataset as your own users.
- Credit the dataset and its licence in anything you publish.
- Do not try to identify people in the data.
