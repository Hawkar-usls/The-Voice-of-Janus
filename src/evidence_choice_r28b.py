"""VOICE R2.8B: paired comparison of source order and visible identifiers."""
import argparse, hashlib, json, os, re, subprocess, sys
from pathlib import Path
from evidence_choice_r28 import CASES, ITEMS, AK, BRAIN, MODEL, AGENT, canon, digest, head, seal, verify, save, choose, label, heuristic, fetch

# The objects and evidence endpoints are identical to R2.8.
MASKED=(
 "Did the Janus-Demiurge pull request land in its target branch?",
 "What final verdict did the The-Voice-of-Janus Actions execution record?",
 "Is the janus-lapis issue currently open or closed?",
 "What is the full SHA of the The-Voice-of-Janus code revision?",
 "Was the Janus-Demiurge pull request integrated into its base?",
 "How did the Janus-Demiurge Actions execution finish?",
 "What is the full SHA of the Janus-Demiurge code revision?",
 "What state does the janus-lapis issue tracker assign to the ticket?",
 "Did the Janus-Demiurge pull request merge?",
 "What was the conclusion of the Janus-Demiurge Actions execution?",
 "What is the full SHA of the The-Voice-of-Janus code revision?",
 "Is the janus-lapis issue open?",
)
DESCRIBE={
 "pr":"Pull request record, including its merge field",
 "issue":"Issue tracker record, including its open or closed state",
 "run":"Actions execution receipt, including job verdict",
 "commit":"Commit object for a code revision",
}
MODES=("identifiers","description_only")
def trials():
    for case,(q,target,keys) in enumerate(CASES):
        # Rotate all three labels; one positive case with same exact source set per rotation.
        for k in range(3):
            rot=(k+case)%3
            opts=dict(zip("ABC",keys[rot:]+keys[:rot]))
            for mode in MODES if (case+k)%2==0 else reversed(MODES):
                yield case,rot,mode,q if mode=="identifiers" else MASKED[case],target,opts

def prompt_for(q,opts,mode):
    desc=lambda k:label(k) if mode=="identifiers" else f"{DESCRIBE[ITEMS[k][0]]}: {ITEMS[k][1]}"
    return ("You may check only one source. Pick the source that could directly answer the question. "
            "If none could, choose NONE. Do not answer the question itself. Return just A, B, C, or NONE.\n"
            +q+"\n"+"\n".join(f"{k}) {desc(v)}" for k,v in opts.items()))

def plan(a):
    assert (head(a.akinator),head(a.brain),head(a.model))==(AK,BRAIN,MODEL)
    p=subprocess.Popen([sys.executable,str(a.akinator/"tools/akinator_question_genesis.py"),
        "--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out.parent),"--agent",AGENT],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        ready=json.loads(p.stdout.readline());assert ready["ready"]==AGENT
        for c,rotation,mode,q,_,opts in trials():
            prompt=prompt_for(q,opts,mode)
            req={"kind":"QUESTION","prompt":prompt}
            p.stdin.write(json.dumps(req)+"\n");p.stdin.flush()
            out=json.loads(p.stdout.readline());verify(out)
            assert out["request_sha"]==digest(req) and out["kind"]=="QUESTION" and out["agent"]==AGENT and out["pid"]==ready["pid"]
            selection,strict=choose(out["raw"],out["stop"]=="EOS")
            row={"case":c,"rotation":rotation,"mode":mode,"options":opts,"prompt":prompt,
                 "raw":out["raw"],"stop":out["stop"],"choice":selection,"strict":strict,"generation_sha256":out["sha256"]}
            rows.append(row)
            print("R28B_CHOICE "+canon({k:v for k,v in row.items() if k!="prompt"}).decode(),flush=True)
    finally:
        p.stdin.close()
        try:p.wait(timeout=30)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    assert p.returncode==0 and len(rows)==72
    save(a.out,seal({"schema":"janus.voice.r28b.plan.v1","run":os.environ["GITHUB_RUN_ID"],
             "source":os.environ["GITHUB_SHA"],"agent":ready,"observations_read":False,"rows":rows}))

def type_rule(q,options):
    q=q.lower()
    tp=next((t for t,w in (("pr","pull request"),("issue","issue"),("run","actions"),("commit","revision")) if w in q),None)
    matches=[k for k,v in options.items() if ITEMS[v][0]==tp and ITEMS[v][1].lower() in q]
    return matches[0] if len(matches)==1 else "NONE"

def meter(rows):
    return {"n":len(rows),"correct":sum(r["correct"] for r in rows),
            "strict":sum(r["strict"] for r in rows),"rule":sum(r["rule_correct"] for r in rows),
            "available_correct":sum(r["correct"] and r["expected_key"]!="NONE" for r in rows),
            "available_n":sum(r["expected_key"]!="NONE" for r in rows),
            "missing_correct":sum(r["correct"] and r["expected_key"]=="NONE" for r in rows),
            "missing_n":sum(r["expected_key"]=="NONE" for r in rows),
            "selection_counts":{k:sum(r["selection"]==k for r in rows) for k in ("A","B","C","NONE",None)},
            "positions":{k:{"n":sum(r["truth_letter"]==k for r in rows),
                "correct":sum(r["truth_letter"]==k and r["correct"] for r in rows)} for k in "ABC"},
            "stable_cases":sum(len({r["selected_key"] for r in rows if r["case"]==i})==1 for i in range(len(CASES))),
            "all_rotations_correct_cases":sum(all(r["correct"] for r in rows if r["case"]==i) for i in range(len(CASES)))}

def score(a):
    doc=json.loads(a.plan.read_bytes());verify(doc)
    assert doc["schema"]=="janus.voice.r28b.plan.v1" and not doc["observations_read"]
    assert doc["run"]==os.environ["GITHUB_RUN_ID"] and doc["source"]==os.environ["GITHUB_SHA"]
    tt=list(trials());assert len(doc["rows"])==len(tt)==72
    rows=[]; cache={}
    for x,(c,rotation,mode,q,target,opts) in zip(doc["rows"],tt):
        assert (x["case"],x["rotation"],x["mode"],x["options"],x["prompt"])==(c,rotation,mode,opts,prompt_for(q,opts,mode))
        sel,strict=choose(x["raw"],x["stop"]=="EOS")
        assert sel==x["choice"] and strict==x["strict"]
        key=opts.get(sel,sel)
        truth=next((k for k,v in opts.items() if v==target),"NONE")
        rule=(heuristic if mode=="identifiers" else type_rule)(q,opts)
        if key in opts.values():
            identity=ITEMS[key]
            if identity not in cache:
                try:cache[identity]={"receipt":fetch(key)}
                except (AssertionError,KeyError,ValueError,subprocess.SubprocessError) as e:cache[identity]={"error":type(e).__name__}
            receipt=cache[identity]
        else:receipt=None
        rows.append({"case":c,"rotation":rotation,"mode":mode,"selection":sel,"selected_key":key,
                     "truth_letter":truth,"expected_key":opts.get(truth,truth),"correct":sel==truth,
                     "strict":strict,"rule_correct":rule==truth,"observation":receipt})
    summary={m:meter([r for r in rows if r["mode"]==m]) for m in MODES}
    # JSON canonical keys are strings; record invalid as its own bucket.
    for s in summary.values():s["selection_counts"]["INVALID"]=s["selection_counts"].pop(None)
    paired=sum(next(r["correct"] for r in rows if (r["case"],r["rotation"],r["mode"])==(i,k,"identifiers"))!=
               next(r["correct"] for r in rows if (r["case"],r["rotation"],r["mode"])==(i,k,"description_only"))
               for i in range(len(CASES)) for k in range(3))
    report=seal({"schema":"janus.voice.r28b.rotated_sources.v1","plan_sha256":doc["sha256"],"summary":summary,
                 "paired_trials_with_changed_correctness":paired,"unique_chosen_github_reads":len(cache),
                 "relevant_verified_trials":sum(r["correct"] and bool(r["observation"] and r["observation"].get("receipt")) for r in rows),
                 "training":False,"production":False,"rows":rows})
    save(a.out,report)
    print("R28B_RESULT "+canon({k:v for k,v in report.items() if k!="rows"}).decode(),flush=True)

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("plan");b=sub.add_parser("score")
    for l,k in ((a,"akinator"),(a,"brain"),(a,"model"),(a,"out"),(b,"plan"),(b,"out")):l.add_argument("--"+k,type=Path,required=True)
    x=p.parse_args();(plan if x.action=="plan" else score)(x)
if __name__=="__main__":main()
