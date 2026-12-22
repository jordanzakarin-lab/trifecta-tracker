import json,re
from update_bills import FILE,STATES,legiscan
d=json.loads(FILE.read_text())["states"]
jobs=[(s,"2026/"+n.replace(" ",""),b["date"]) for s,e in d.items() if s not in STATES for b in e["completed"] for n in re.findall(r"\b[A-Z]{1,3} \d+",b.get("bill") or "")]
jobs+=[("TX","2025/HB9","signed"),("TX","2025/SB3","vetoed 2025-06-22"),("TX","2025/HB2","signed"),("TX","2025/SB31","signed")]
for s,r,x in jobs:
    try: a=legiscan(s,r);print("CHECK",s,r,a[0],a[1],"| ours",x)
    except Exception as e: print("CHECK",s,r,type(e).__name__,str(e)[:60].replace("key=",""),"| ours",x)
