import os, sys, tempfile, numpy as np, pandas as pd
os.environ["F1_ROOT"]=tempfile.mkdtemp()   # synthetic software-test data never touches real folders
ROOT=os.path.dirname(os.path.dirname(__file__)); sys.path.insert(0,ROOT)
from f1dna import data, train, config as C
from streamlit.testing.v1 import AppTest

def pages():
    script=f"""
import sys; sys.path.insert(0,{ROOT!r})
import streamlit as st
from dashboard import brand, lab
getattr(brand,st.session_state.n,None) and getattr(brand,st.session_state.n)() if hasattr(brand,st.session_state.n) else getattr(lab,st.session_state.n)()
"""
    for n in ["grid","garage","about","telemetry","identify","showdown","research"]:
        at=AppTest.from_string(script,default_timeout=60); at.session_state.n=n; at.run()
        assert not at.exception,(n,at.exception)
        if n=="identify" and at.button: at.button[0].click().run(); assert not at.exception

def test_resample():
    assert data.resample(np.linspace(0,5000,400),np.ones((400,5))).shape==(5,200)
    assert data.resample(np.linspace(0,100,400),np.ones((400,5))) is None

def test_before_and_after_training():
    app=AppTest.from_file(os.path.join(ROOT,"app.py"),default_timeout=60).run(); assert not app.exception
    pages()
    rows=[dict(Driver=d,Team=t,round=r,event=f"Test {r}",session=s,lap=l) for r in range(1,9) for s in "RQ"
          for d,t in [("VER","Red Bull"),("PER","Red Bull"),("LEC","Ferrari"),("SAI","Ferrari")] for l in range(1,4)]
    C.PROC.mkdir(parents=True)
    data.save(C.PROC/"laps.npz",np.random.rand(len(rows),5,200).astype(np.float32),pd.DataFrame(rows))
    train.run(epochs=1)
    assert (C.ART/"model.pt").exists() and (C.ART/"results.json").exists()
    pages()
