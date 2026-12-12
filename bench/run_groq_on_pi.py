import os, asyncio, json, time, sys
from pathlib import Path
for line in (Path.home()/"BOT"/".env").read_text(errors="ignore").splitlines():
    line=line.strip()
    if line and not line.startswith("#") and "=" in line:
        k,v=line.split("=",1); k=k.strip()
        if k=="GROQ_API_KEY" and k not in os.environ:
            os.environ[k]=v.strip().strip('"').strip("'")
from groq import AsyncGroq
MODEL="openai/gpt-oss-20b"
async def main():
    client=AsyncGroq(api_key=os.environ["GROQ_API_KEY"], max_retries=0, timeout=120.0)
    rows=[json.loads(l) for l in Path("/tmp/smoke4.jsonl").read_text().splitlines() if l.strip()]
    out=open("/tmp/smoke4_results.jsonl","w")
    for row in rows:
        t0=time.time(); rec={"id":row["id"],"category":row["category"],"condition":row["condition"],"gold":row["gold"],"model":MODEL,"answer":"","error":"","seconds":0.0}
        try:
            r=await client.chat.completions.create(model=MODEL, messages=[{"role":"system","content":"You are a careful assistant. Follow the user instruction exactly and answer briefly."},{"role":"user","content":row["prompt"]}], max_tokens=1024, temperature=0)
            rec["answer"]=r.choices[0].message.content or ""
            rec["usage"]=str(r.usage)
        except Exception as e:
            rec["error"]=f"{type(e).__name__}: {str(e)[:300]}"
        rec["seconds"]=round(time.time()-t0,2)
        out.write(json.dumps(rec, ensure_ascii=False)+"\n"); out.flush()
        print(row["id"], "err" if rec["error"] else "ok", rec["seconds"], repr(rec["answer"][:80]), rec["error"][:120], flush=True)
    out.close()
asyncio.run(main())
