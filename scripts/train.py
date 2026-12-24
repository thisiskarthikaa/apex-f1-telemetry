import sys, argparse; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parents[1]))
from f1dna.train import run
a=argparse.ArgumentParser(); a.add_argument("--epochs",type=int,default=40); a.add_argument("--no-ablation",action="store_true")
o=a.parse_args(); run(o.epochs,not o.no_ablation)
