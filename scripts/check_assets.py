"""List every photo slot and whether it is filled. Writes ASSETS.md."""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parents[1]))
from f1dna import config as C
rows=[("hero","Landing page: wide 2024 racing action shot, 2400px+")]
rows+=[(f"car_{t}",f"2024 {t} {v[1]} on track, landscape") for t,v in C.TEAMS.items()]
rows+=[(f"driver_{k}",f"2024 portrait of {v['name']}, head in upper half") for k,v in C.DRIVERS.items()]
rows+=[(f"circuit_{k}",f"{v}, landscape") for k,v in C.CIRCUITS.items()]
have=lambda k:any((C.IMG/f"{k}.{e}").exists() for e in("jpg","jpeg","png","webp"))
out=["# Photo slots","Put files in `assets/images/` as `<name>.jpg` (or png, webp) and add author, licence and source to `credits.json`.","","| Name | Needed | Present |","|---|---|---|"]+[f"| {k} | {d} | {'yes' if have(k) else 'MISSING'} |" for k,d in rows]
(C.CODE/"ASSETS.md").write_text("\n".join(out)+"\n",encoding="utf-8")
print(sum(have(k) for k,_ in rows),"of",len(rows),"filled. See ASSETS.md")
