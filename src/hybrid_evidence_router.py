"""VOICE: deterministic routes for exact PR targets, guarded model fallback for ambiguity."""
import argparse, collections, hashlib, json, os, re, subprocess, sys
from pathlib import Path
from inferential_intelligence_r27 import AK, BRAIN, MODEL, AGENT, canon, digest, head, seal, verify, save

REPO="Janus-Demiurge"
LABELS={
 969:"EGO: original mutant critic and shadow adversarial evaluation",
 1153:"EGO: independent exam handoff, custody and reviewer eligibility contract",
 1085:"GRAF: compare matched neural training with and without memory content",
 1098:"CONDUCTOR: preserve exact causality from observation to the native thinking job",
 1170:"MAAT and NIMB: lossless archive for gradient receipts under a budget",
 1171:"TACHYON: feature-based estimates of memory usefulness and abstention",
 1175:"RIVER and NIMB: byte-exact recovery of the first research-memory generation",
 1003:"NEURALESE and AKINATOR: semantic question training across property combinations",
}
CASES=(
 ("Is PR Janus-Demiurge #969 merged?", (969,1153,1003),969),
 ("Is PR Janus-Demiurge #1170 merged?", (1171,1175,1170),1170),
 ("Is PR Janus-Demiurge #555555 merged?",(969,1153,1003),None),
 ("Is PR Janus-Demiurge #1098 merged?",(1085,1098,1171),1098),
 ("Which change first supplied the internal critic, rather than deciding who can hold the evidence?",(969,1153,1003),969),
 ("I need the change that sets out how a reviewer can control blind exam materials, not the critic implementation.",(969,1153,1003),1153),
 ("Which change would let me recover every detail of past update measurements without dropping any when storage is budgeted?", (1171,1175,1170),1170),
 ("Find the change that predicts which old experience is worth consulting and can decline when evidence is weak.",(1171,1175,1170),1171),
 ("Find the change that brings back the original research state exactly after moving to another runner.",(1171,1175,1170),1175),
 ("Which change tests whether feeding archived content into a training batch makes a difference against a comparable run?",(1085,1098,1171),1085),
 ("Find the fix that makes a thought step demonstrably consume the observation produced by its own execution.",(1085,1098,1171),1098),
 ("Which change taught the system to ask a useful question about an unfamiliar combination of semantic attributes?",(969,1153,1003),1003),
 ("Find the change that converts Echo Pyramid stereo PCM to a mono waveform.",(969,1153,1003),None),
 ("Find the change that adds multilingual microphone device switching.",(1170,1171,1175),None),
)
LETTERS="ABC"
def exact(q,numbers):
    m=re.fullmatch(r"Is PR Janus-Demiurge #([1-9][0-9]{0,8}) merged\?",q,re.I)
    if not m:return False,None
    n=int(m[1]);return True,n if n in numbers else None
def decode(s):
    s=s.strip().upper()
    return s if s in ("A","B","C","NONE") else None
def wordset(s):return set(re.findall(r"[a-z]{4,}",s.lower()))
def lexical(question,numbers):
    q=wordset(question)
    rank=sorted(((len(q&wordset(LABELS[n])),n) for n in numbers),reverse=True)
    return rank[0][1] if rank[0][0]>0 and rank[0][0]>rank[1][0] else None
def prompt_for(q,options):
    return ("Select the one record whose stated scope best fits the request. "
        "If no record matches, choose NONE. Return only A, B, C, or NONE.\nRequest: "+q+"\n"
        +"\n".join(f"{k}) {LABELS[n]}" for k,n in options.items()))
def vote(choices):
    return choices[0] if len(choices)==3 and len(set(choices))==1 and choices[0]!="INVALID" else "HOLD"
def plan(a):
    assert (head(a.akinator),head(a.brain),head(a.model))==(AK,BRAIN,MODEL)
    p=subprocess.Popen([sys.executable,str(a.akinator/"tools/akinator_question_genesis.py"),
      "--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out.parent),"--agent",AGENT],
      stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        ready=json.loads(p.stdout.readline());assert ready["ready"]==AGENT
        for i,(q,items,_) in enumerate(CASES):
            matched,target=exact(q,items)
            choices=[];attempts=[]
            if not matched:
                for k in range(3):
                    rot=(i+k)%3
                    options=dict(zip(LETTERS,items[rot:]+items[:rot]))
                    req={"kind":"QUESTION","prompt":prompt_for(q,options)}
                    p.stdin.write(json.dumps(req)+"\n");p.stdin.flush()
                    response=json.loads(p.stdout.readline());verify(response)
                    assert response["kind"]==req["kind"] and response["request_sha"]==digest(req)
                    assert (response["agent"],response["pid"])==(ready["ready"],ready["pid"])
                    letter=decode(response["raw"]) if response["stop"]=="EOS" else None
                    choices.append(options.get(letter,"NONE" if letter=="NONE" else "INVALID"))
                    attempts.append({"options":options,"raw":response["raw"],"choice":choices[-1],"worker_receipt":response})
                target=vote(choices)
            row={"case":i,"route":"EXACT_ID" if matched else "MODEL_IF_STABLE",
                 "selected":target,"attempts":attempts}
            rows.append(row)
            print("HYBRID_ROUTE "+canon({**row,"attempts":choices}).decode(),flush=True)
    finally:
        p.stdin.close()
        try:p.wait(timeout=30)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    assert p.returncode==0
    save(a.out,seal({"schema":"janus.voice.hybrid_routing.plan.v1","run":os.environ["GITHUB_RUN_ID"],
                    "sha":os.environ["GITHUB_SHA"],"agent":ready,"rows":rows,"observations_read":False}))
def fetch(number):
    assert number in LABELS
    path=f"repos/Hawkar-usls/{REPO}/pulls/{number}"
    raw=subprocess.check_output(["gh","api",path],timeout=20)
    assert 0<len(raw)<2000000
    o=json.loads(raw)
    assert o["number"]==number and o["base"]["repo"]["full_name"]==f"Hawkar-usls/{REPO}"
    assert type(o["merged"]) is bool
    return {"endpoint":path,"merged":o["merged"],"receipt_sha256":hashlib.sha256(raw).hexdigest()}
def score(a):
    d=json.loads(a.plan.read_bytes());verify(d)
    assert d["schema"]=="janus.voice.hybrid_routing.plan.v1" and d["observations_read"] is False
    assert d["run"]==os.environ["GITHUB_RUN_ID"] and d["sha"]==os.environ["GITHUB_SHA"]
    assert len(d["rows"])==len(CASES)
    rows=[];cache={}
    for i,((q,items,expected),r) in enumerate(zip(CASES,d["rows"])):
        assert r["case"]==i
        matched,det=exact(q,items)
        assert r["route"]==("EXACT_ID" if matched else "MODEL_IF_STABLE")
        assert len(r["attempts"])==(0 if matched else 3)
        for z,tryrow in enumerate(r["attempts"]):
            off=(i+z)%3;opts=dict(zip(LETTERS,items[off:]+items[:off]))
            assert opts==tryrow["options"]
            w=tryrow["worker_receipt"];verify(w)
            assert w["request_sha"]==digest({"kind":"QUESTION","prompt":prompt_for(q,opts)}) and w["raw"]==tryrow["raw"]
            assert w["kind"]=="QUESTION" and (w["agent"],w["pid"])==(d["agent"]["ready"],d["agent"]["pid"])
            letter=decode(w["raw"]) if w["stop"]=="EOS" else None
            assert opts.get(letter,"NONE" if letter=="NONE" else "INVALID")==tryrow["choice"]
        n=r["selected"]
        assert n==(det if matched else vote([k["choice"] for k in r["attempts"]]))
        receipt=None
        if type(n) is int:
            assert n in items
            if n not in cache:
                try:cache[n]={"source":fetch(n)}
                except (AssertionError,KeyError,ValueError,subprocess.SubprocessError) as e:cache[n]={"error":type(e).__name__}
            receipt=cache[n]
        correct=n==expected or (n=="NONE" and expected is None)
        row={"case":i,"question":q,"route":r["route"],"expected":expected,"picked":n,
             "blind_rotation_choices":[x["choice"] for x in r["attempts"]],"verified_lookup":receipt,
             "correct":correct,"lexical_correct":lexical(q,items)==expected,"first_correct":items[0]==expected}
        rows.append(row);print("HYBRID_OBS "+canon(row).decode(),flush=True)
    agg={}
    for route in ("EXACT_ID","MODEL_IF_STABLE"):
        rr=[r for r in rows if r["route"]==route];agg[route]={"correct":sum(r["correct"] for r in rr),"n":len(rr),
          "lexical":sum(r["lexical_correct"] for r in rr),"first":sum(r["first_correct"] for r in rr),
          "hold":sum(r["picked"]=="HOLD" for r in rr),"wrong_lookups":sum(not r["correct"] and type(r["picked"]) is int for r in rr),
          "verified_right":sum(r["correct"] and bool(r["verified_lookup"] and r["verified_lookup"].get("source")) for r in rr)}
    out=seal({"schema":"janus.voice.hybrid_routing.result.v1","run":d["run"],"plan_sha":d["sha256"],
             "summary":agg,"rows":rows,"source_network_reads":len(cache),"training":False,"permissions_change":False})
    save(a.out,out)
    print("HYBRID_RESULT "+canon({k:v for k,v in out.items() if k!="rows"}).decode(),flush=True)
def selftest():
    assert exact("Is PR Janus-Demiurge #969 merged?",(969,))==(True,969)
    assert exact("Is PR Janus-Demiurge #969 merged?",(1170,))==(True,None)
    assert exact("Is PR unknown #969 merged?",(969,))==(False,None)
    assert vote([969,969,969])==969 and vote([969,969,"NONE"])=="HOLD"
    assert vote(["INVALID"]*3)=="HOLD" and vote(["NONE"]*3)=="NONE"
    for _,items,expected in CASES:
        assert len(set(items))==3 and set(items)<=LABELS.keys() and (expected is None or expected in items)
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("plan");b=sub.add_parser("score");sub.add_parser("selftest")
    for l,k in ((a,"akinator"),(a,"brain"),(a,"model"),(a,"out"),(b,"plan"),(b,"out")):l.add_argument("--"+k,type=Path,required=True)
    x=p.parse_args()
    if x.action=="selftest":selftest()
    else:(plan if x.action=="plan" else score)(x)
if __name__=="__main__":main()
