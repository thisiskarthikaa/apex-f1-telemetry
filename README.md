# F1 Driver DNA
Identify a Formula 1 driver from lap telemetry. See [METHODOLOGY.md](METHODOLOGY.md) for objective, architecture, experiments and limitations.

**Technologies:** Python, FastF1, NumPy, Pandas, PyTorch, scikit-learn, Streamlit, Plotly.

## Windows setup (PowerShell, in C:\Dev\f1-driver-dna)
```powershell
py -3.14 -m venv .venv
Set-ExecutionPolicy -Scope Process RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
# NVIDIA GPU build of PyTorch first (check the current command at pytorch.org)
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements.txt pytest
python -c "import torch; print(torch.cuda.is_available())"   # False = trains on CPU
python -m pytest -q
python scripts/fetch_assets.py     # photos + attribution
python scripts/check_assets.py     # lists missing photos; check each is from 2024
streamlit run app.py               # works before training; Ctrl+C to stop
python scripts/download.py         # long; rerun if rate limited or interrupted
python scripts/preprocess.py
python scripts/train.py            # trains A-C and ablation, writes artifacts/
python scripts/evaluate.py
streamlit run app.py
```

## GitHub
```powershell
git init
git add .
git commit -m "F1 Driver DNA"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/f1-driver-dna.git
git push -u origin main
```

## Streamlit Community Cloud
1. After training, `git add artifacts assets/images`, commit and push. Model files are small; `demo_laps.npz` holds a few held-out laps per driver so the site works without the full dataset.
2. At share.streamlit.io create an app from the repo with main file `app.py`; choose Python 3.14 (or 3.12) in advanced settings.
3. Check the FastF1 data terms before publishing telemetry. The project has not been deployed or verified online.

## Results
Not yet available: run the pipeline, then copy the output of `evaluate.py` here.

## Screenshots
Add your own after running the app.

## Acknowledgements
FastF1 for data access; Wikimedia Commons photographers (credited beside each photo and in `assets/images/credits.json`).
