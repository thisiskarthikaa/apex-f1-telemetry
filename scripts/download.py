import sys, argparse; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parents[1]))
from f1dna.data import download
a=argparse.ArgumentParser(); a.add_argument("--rounds",type=int,nargs="*"); download(a.parse_args().rounds)
