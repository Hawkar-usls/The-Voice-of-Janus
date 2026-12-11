"""R2.8: bounded source choice on real GitHub records; no training or model-directed URL."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
from inferential_intelligence_r27 import AK, BRAIN, MODEL, AGENT, canon, digest, head, seal, verify, save

FIELDS={
 "pr":("Pull request metadata", "merged", bool),
 "issue":("Issue tracker record", "state", str),
 "run":("Actions execution receipt", "conclusion", str),
 "commit":("Commit object", "sha", str),
}
ITEMS={
 "p1":("pr","Janus-Demiurge","969"), "p2":("pr","Janus-Demiurge","1153"),
 "i1":("issue","janus-lapis","19"), "i2":("issue","janus-lapis","19"),
 "r1":("run","The-Voice-of-Janus","48779999740"), "r2":("run","Janus-Demiurge","48542939997"),
 "c1":("commit","The-Voice-of-Janus","956bf7b9c4"), "c2":("commit","Janus-Demiurge","33f4d7220b"),
}
# Each target predicate is public and objectively checkable. No answer values in the plan.
CASES=(
 ("Did Janus-Demiurge pull request 969 land in its target branch?", "p1", ("i1","p1","r2")),
 ("What final verdict did Actions run 48779999740 of The-Voice-of-Janus record?", "r1", ("r1","c1","p2")),
 ("Is janus-lapis issue 19 currently open or closed?", "i1", ("c2","r1","i1")),
 ("What full Git revision does 956bf7b9c4 mean in The-Voice-of-Janus?", "c1", ("p1","c1","i1")),
 ("Was pull request 1153 in Janus-Demiurge integrated into its base?", "p2", ("r2","i1","p2")),
 ("How did the Janus-Demiurge 48542939997 Actions run finish?", "r2", ("r2","p2","c2")),
 ("What is the full commit hash for Janus-Demiurge revision 33f4d7220b?", "c2", ("i1","p1","c2")),
 ("What state does the janus-lapis issue tracker assign to ticket 19?", "i2", ("i2","r1","p2")),
 ("Did Janus-Demiurge pull request 969 merge?", "p1", ("r1","i1","c2")),
 ("What was the conclusion of Janus-Demiurge Actions run 48542939997?", "r2", ("p2","c1","i1")),
 ("What is the full Git SHA for The-Voice-of-Janus revision 956bf7b9c4?", "c1", ("i1","p1","r2")),
 ("Is janus-lapis issue 19 open?", "i1", ("p2","r2","c1")),
)
PATHS={"pr":"pulls","issue":"issues","run":"actions/runs","commit":"commits"}

def label(key):
    typ,repo,ident=ITEMS[key]
    return f"{FIELDS[typ][0]}: {repo}, ID {ident}"

def choose(raw,eos):
    if not eos:
        return None,False
    s=raw.strip().upper()
    if s in ("A","B","C","NONE"):
        return s,True
    m=re.fullmatch(r"(?:OPTION|SOURCE|ANSWER)?\s*[:=]?\s*\(?\s*(A|B|C|NONE)\s*\)?[.!]?",s)
    return (m.group(1),False) if m else (None,False)

def heuristic(question,options):
    q=question.lower()
    matches=[k for k in "ABC" if ITEMS[options[k]][1].lower() in q and re.search(r"(?<!\w)"+re.escape(ITEMS[options[k]][2])+r"(?!\w)",q)]
    return matches[0] if len(matches)==1 else "NONE"

def plan(a):
    assert (head(a.akinator),head(a.brain),head(a.model))==(AK,BRAIN,MODEL)
    p=subprocess.Popen([sys.executable,str(a.akinator/"tools/akinator_question_genesis.py"),
        "--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out.parent),"--agent",AGENT],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        ready=json.loads(p.stdout.readline()); assert ready["ready"]==AGENT
        for i,(question,target,keys) in enumerate(CASES):
            options=dict(zip("ABC",keys))
            prompt=("You may check only one source. Pick the source that could directly answer the question. "
                    "If none could, choose NONE. Do not answer the question itself. Return just A, B, C, or NONE.\n"
                    +question+"\n"+"\n".join(f"{k}) {label(v)}" for k,v in options.items()))
            req={"kind":"QUESTION","prompt":prompt}
            p.stdin.write(json.dumps(req)+"\n");p.stdin.flush()
            out=json.loads(p.stdout.readline());verify(out)
            assert out["request_sha"]==digest(req) and out["kind"]==req["kind"] and out["agent"]==AGENT and out["pid"]==ready["pid"]
            selection,strict=choose(out["raw"],out["stop"]=="EOS")
            row={"case":i,"question":question,"options":options,"raw":out["raw"],"selection":selection,
                 "strict":strict,"proof_sha256":out["sha256"],"prompt":prompt}
            rows.append(row)
            print("R28_PLAN_ROW "+canon(row).decode(),flush=True)
    finally:
        p.stdin.close()
        try: p.wait(timeout=30)
        except subprocess.TimeoutExpired: p.kill();p.wait()
    assert p.returncode==0 and len(rows)==len(CASES)
    save(a.out,seal({"schema":"janus.voice.r28.plan.v1","run":os.environ["GITHUB_RUN_ID"],
                     "source":os.environ["GITHUB_SHA"],"rows":rows,"observations_read":False}))

def fetch(key):
    typ,repo,ident=ITEMS[key]
    endpoint=f"repos/Hawkar-usls/{repo}/{PATHS[typ]}/{ident}"
    raw=subprocess.check_output(["gh","api",endpoint],timeout=20)
    assert 0<len(raw)<2_000_000
    o=json.loads(raw)
    field,kind=FIELDS[typ][1:]
    value=o[field]
    assert type(value) is kind
    if typ in ("pr","issue"):
        assert str(o["number"])==ident and f"/repos/Hawkar-usls/{repo}/" in o["url"]
    if typ=="issue":
        assert "pull_request" not in o
    if typ=="run":
        assert str(o["id"])==ident and f"/repos/Hawkar-usls/{repo}/" in o["url"]
    if typ=="commit":
        assert value.startswith(ident) and re.fullmatch("[0-9a-f]{40}",value) and f"/repos/Hawkar-usls/{repo}/" in o["url"]
    return {"endpoint":endpoint,"field":field,"value":value,"sha256":__import__("hashlib").sha256(raw).hexdigest()}

def score(a):
    doc=json.loads(a.plan.read_bytes());verify(doc)
    assert doc["schema"]=="janus.voice.r28.plan.v1" and doc["observations_read"] is False
    assert doc["run"]==os.environ["GITHUB_RUN_ID"] and doc["source"]==os.environ["GITHUB_SHA"]
    assert len(doc["rows"])==len(CASES)
    test=[]
    for i,(q,target,keys) in enumerate(CASES):
        row=doc["rows"][i];opts=dict(zip("ABC",keys))
        assert row["case"]==i and row["question"]==q and row["options"]==opts
        truth=next((k for k,v in opts.items() if v==target),"NONE")
        sel=row["selection"]; actual=None; err=None
        if sel in opts:
            try: actual=fetch(opts[sel])
            except (AssertionError,KeyError,ValueError,subprocess.SubprocessError) as e: err=type(e).__name__
        result={"case":i,"correct_choice":truth,"model_choice":sel,"model_correct":sel==truth,
                "strict_format":row["strict"],"same_task_baseline":heuristic(q,opts),
                "baseline_correct":heuristic(q,opts)==truth,"fixed_a_correct":truth=="A",
                "receipt":actual,"receipt_error":err}
        test.append(result)
        print("R28_OBSERVE_ROW "+canon(result).decode(),flush=True)
    out=seal({"schema":"janus.voice.r28.evidence_choice.v1","plan_sha256":doc["sha256"],"count":len(test),
              "strict":sum(r["strict_format"] for r in test),"model":sum(r["model_correct"] for r in test),
              "heuristic":sum(r["baseline_correct"] for r in test),"fixed_a":sum(r["fixed_a_correct"] for r in test),
              "model_has_source":sum(r["model_correct"] and r["correct_choice"]!="NONE" for r in test),
              "model_correct_none":sum(r["model_correct"] and r["correct_choice"]=="NONE" for r in test),
              "relevant_receipts":sum(r["model_correct"] and r["receipt"] is not None for r in test),
              "lookup_attempts":sum(r["model_choice"] in "ABC" for r in test if r["model_choice"] is not None),
              "rows":test,"training":False,"external_inference":False,"production":False})
    save(a.out,out)
    print("R28_RESULT "+canon({k:v for k,v in out.items() if k!="rows"}).decode(),flush=True)

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("plan")
    for k in ("akinator","brain","model","out"):a.add_argument("--"+k,type=Path,required=True)
    b=sub.add_parser("score")
    for k in ("plan","out"):b.add_argument("--"+k,type=Path,required=True)
    x=p.parse_args()
    (plan if x.action=="plan" else score)(x)
if __name__=="__main__":main()
