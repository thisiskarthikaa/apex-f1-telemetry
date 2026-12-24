import os
from pathlib import Path
CODE=Path(__file__).resolve().parents[1]
ROOT=Path(os.getenv("F1_ROOT",CODE))
CACHE,RAW,PROC,ART=ROOT/"data/cache",ROOT/"data/raw",ROOT/"data/processed",ROOT/"artifacts"
IMG=CODE/"assets/images"
YEAR,POINTS,SEED=2024,200,42
CHANNELS=["Speed","Throttle","Brake","nGear","RPM"]
# team: (colour, car, Wikipedia article for the car)
TEAMS={"Red Bull":("#3671C6","RB20","Red Bull Racing RB20"),"Ferrari":("#E8002D","SF-24","Ferrari SF-24"),
"McLaren":("#FF8000","MCL38","McLaren MCL38"),"Mercedes":("#27F4D2","W15","Mercedes W15"),
"Aston Martin":("#229971","AMR24","Aston Martin AMR24"),"Alpine":("#0093CC","A524","Alpine A524"),
"Williams":("#64C4FF","FW46","Williams FW46"),"RB":("#6692FF","VCARB 01","VCARB 01"),
"Kick Sauber":("#52E252","C44","Sauber C44"),"Haas":("#B6BABD","VF-24","Haas VF-24")}
_D="""VER|1|Max Verstappen|Dutch|Red Bull
PER|11|Sergio Pérez|Mexican|Red Bull
LEC|16|Charles Leclerc|Monégasque|Ferrari
SAI|55|Carlos Sainz Jr.|Spanish|Ferrari
NOR|4|Lando Norris|British|McLaren
PIA|81|Oscar Piastri|Australian|McLaren
HAM|44|Lewis Hamilton|British|Mercedes
RUS|63|George Russell (racing driver)|British|Mercedes
ALO|14|Fernando Alonso|Spanish|Aston Martin
STR|18|Lance Stroll|Canadian|Aston Martin
GAS|10|Pierre Gasly|French|Alpine
OCO|31|Esteban Ocon|French|Alpine
DOO|61|Jack Doohan|Australian|Alpine
ALB|23|Alexander Albon|Thai|Williams
SAR|2|Logan Sargeant|American|Williams
COL|43|Franco Colapinto|Argentine|Williams
TSU|22|Yuki Tsunoda|Japanese|RB
RIC|3|Daniel Ricciardo|Australian|RB
LAW|30|Liam Lawson|New Zealander|RB
BOT|77|Valtteri Bottas|Finnish|Kick Sauber
ZHO|24|Zhou Guanyu|Chinese|Kick Sauber
HUL|27|Nico Hülkenberg|German|Haas
MAG|20|Kevin Magnussen|Danish|Haas
BEA|38|Oliver Bearman|British|Ferrari / Haas"""
DRIVERS={c:dict(number=int(n),article=a,name=a.split(" (")[0],nationality=x,team=t) for c,n,a,x,t in (l.split("|") for l in _D.splitlines())}
CIRCUITS={"Monaco":"Circuit de Monaco","Silverstone":"Silverstone Circuit","Spa":"Circuit de Spa-Francorchamps","Monza":"Monza Circuit","Suzuka":"Suzuka International Racing Course"}
def team_of(code): return DRIVERS[code]["team"].split(" / ")[0]
