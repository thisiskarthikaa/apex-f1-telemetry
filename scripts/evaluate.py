import sys, json; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parents[1]))
from f1dna import config as C
for name,m in json.loads((C.ART/"results.json").read_text())["experiments"].items():
    print(f"{name:16} acc {m['accuracy']:.3f} bal {m['balanced_accuracy']:.3f} F1 {m['macro_f1']:.3f} teammate {m['teammate_accuracy']} chance {m['chance']:.3f}")
