# Group 98 | ACDC business dashboard

The main notebook is the single source of preprocessing, clustering, segment names and member assignments. The dashboard reads its generated export and calculates descriptive summaries from those records. The financial analysis uses the same export.

## Run

Extract the ZIP and open a terminal in this folder.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The included `.cache` is a generated copy of the main notebook's export. It lets the dashboard start immediately. If the notebook or `data/acdc_clean.csv` changes, the application detects the change and runs the notebook's code cells in order to regenerate the export. This can take several minutes. Only run notebooks you trust because their code is executed. The notebook must retain its final export cell, which writes `acdc_segments.csv` in the working directory.

To generate or check the export separately, run

```bash
python notebook_data.py
```

Delete `.cache` to force a fresh run. The cache manifest records hashes of the notebook, input and export. The dashboard does not maintain a second clustering implementation.

## Explore

Choose a final segment to see its size, plan mix and measured characteristics relative to the filtered population. Advanced filters use the notebook's intermediate value, behaviour and service assignments. Labels show group IDs and observed medians. Group IDs are ordered separately within each perspective and are distinct from final segment IDs.

The dashboard calculates descriptive statistics from available records. Missing values are excluded from medians. The ranking of distinguishing metrics uses absolute median differences divided by the current view's interquartile range, or standard deviation when that range is zero. This is a display heuristic, not a significance test. The notebook may use imputed values for modelling, so displayed observed medians can differ from its profiling tables.

Active status refers to the 2023 extraction date. Historical monthly revenue is recorded lifetime revenue divided by tenure. It is not a forecast or profit.

## Financial analysis

Open `Financial_Impact.ipynb` using Jupyter.

```bash
python -m notebook Financial_Impact.ipynb
```

The analysis uses `finance.py` and the same generated export. Costs, margins, follow-up months and incremental retention are unknown and must be documented before estimating ROI. The PDF is a snapshot of the analysis. Regenerate it with `python build_report.py` after changing the data or model.

## Files

- `Main_Notebook.ipynb` contains the main modelling workflow and export cell.
- `data/acdc_clean.csv` is the cleaned input from the EDA stage.
- `notebook_data.py` runs the notebook and manages the generated export cache.
- `app.py` defines the Streamlit interface.
- `profiles.py` calculates display statistics and holds field labels and units.
- `finance.py` contains the financial formulas used by the notebook and report.
- `Financial_Impact.ipynb` explains the financial analysis.
- `build_report.py` regenerates the PDF report.
- `Group98_Financial_Impact.pdf` is the readable report.
- `requirements.txt` lists dependencies.
- `.gitignore` excludes local caches, credentials and CSV data from new Git tracking.

Keep member-level data in an approved environment. Publish data only with authorization. A public repository may require an approved demonstration dataset and a way to obtain the input locally.
