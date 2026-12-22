import json,re
import update_bills as U
seen={}
def api(op,**a):
    x=U.legiscan_api(op,**a)
    if op=="getBill": seen["b"]=x["bill"]
    return x
d=json.loads(U.FILE.read_text())["states"]
jobs=[(s,"2026/"+n.replace(" ",""),b["date"]) for s,e in d.items() if s in ("CT","NC","IL") for b in e["completed"] for n in re.findall(r"\b[A-Z]{1,3} \d+",b.get("bill") or "")]
jobs+=[("TX","2025/SB3","vetoed 2025-06-22"),("ME","2026/LD2000",""),("ME","2026/LD517",""),("ME","2026/LD1911",""),("ME","2026/LD468",""),("MD","2026/HB447",""),("IL","2026/HB5472",""),("WI","2026/SB23",""),("RI","2026/H8005",""),("OR","2026/HB4018",""),("PA","2026/HB558","")]
for s,r,x in jobs:
    try:
        a=U.legiscan(s,r,api);b=seen["b"];print("CHECK",s,r,a[0],a[1],"| ours",x,"| ev",[(p["date"],p["event"]) for p in b["progress"] if int(p["event"]) in (3,4,5,7,8)],"" if x else [(h["date"],h["action"][:90]) for h in b["history"][-7:]])
    except Exception as e: print("CHECK",s,r,type(e).__name__,"| ours",x)
