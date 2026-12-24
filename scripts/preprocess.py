import sys, argparse; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parents[1]))
from f1dna.data import preprocess
a=argparse.ArgumentParser(); a.add_argument("--min-laps",type=int,default=100); preprocess(a.parse_args().min_laps)
