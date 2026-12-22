import update_bills as U
seen={}
def api(op,**a):
    x=U.legiscan_api(op,**a)
    if op=="getBill": seen["b"]=x["bill"]
    if op=="getSessionList": print("CHECK sessions",a,[(s["session_name"],s["special"],s["year_start"]) for s in x["sessions"][:4]])
    if op=="getMasterList": print("CHECK numbers",[b["number"] for k,b in x["masterlist"].items() if k!="session"][:3])
    return x
for s,r in [("CT","2026/SB196"),("CT","2026/HB5001"),("CT","2026/SB83"),("CT","2025/HB5002"),("NC","2026/HB696"),("NC","2026/SB257"),("NC","2026/HB1104"),("NC","2025/HB171"),("CO","2026/SB189"),("CO","2026/HB1001"),("CO","2025/SB5"),("AZ","2025/SB1109"),("ME","2026/LD2000"),("ME","2026/LD1911"),("MN","2026/HF4240"),("GA","2026/HB463"),("HI","2027/HB1"),("CO","2027/HB1001")]:
    try:
        a=U.legiscan(s,r,api);b=seen["b"];print("CHECK",s,r,a[0],a[1],"| ev",[(p["date"],p["event"]) for p in b["progress"] if int(p["event"])>2 and int(p["event"])<9],[(h["date"],h["action"][:70]) for h in b["history"][-3:]])
    except Exception as e: print("CHECK",s,r,type(e).__name__)
