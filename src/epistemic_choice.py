"""Bounded native AKINATOR selection of evidence requests from real failures.
No provider inference, arbitrary model-directed network, or weight updates.
"""
import argparse,json,hashlib,os,re,subprocess,sys,time
from pathlib import Path
from inferential_intelligence_r27 import AK,BRAIN,MODEL,AGENT,canon,digest,seal,verify,head,save
from predictive_curiosity_repair import conductor_binding

# Operator-supplied source menu. The model chooses a request, not a shell command.
CASES=(
 ("cohort","The live feature audit had 52 training and 32 test records, yet its class coverage gate failed. Which missing knowledge should be investigated before fitting?",
  (("1","class imbalance","Class distribution and mature outcome contrast"),("2","audio synthesis","Audio waveform fidelity"),("3","gradient clipping","Gradient clipping configuration"))),
 ("regression","Two protected learning methods worsened held-out Brier scores; changing the loss did not resolve the failure. Which evidence should be sought before another weight update?",
  (("1","PR review","Availability of potentially predictive PR evidence"),("2","voice rendering","Voice rendering parameters"),("3","neural cache","Runner cache occupancy"))),
 ("provenance","A retrieved memory has a matching content hash, but that does not prove its claim. What knowledge should be sought before admitting it as evidence?",
  (("1","wave segmentation","Acoustic segmentation"),("2","FUNDAMENTUM","Independent evidence and claim provenance"),("3","runner cache","Runner cache usage")))
)
# Expected option is only a diagnostic operator reference; not sent as a label.
EXPECTED={"cohort":"1","regression":"1","provenance":"2"}
def choice(raw):
    # Accept a single enumerated option, no free-text command interpretation.
    m=re.fullmatch(r"\s*([123])\s*[.)]?\s*",raw)
    return m.group(1) if m else None
def main():
    p=argparse.ArgumentParser()
    for k in ("akinator","brain","model","parent","out","evidence"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();binding=conductor_binding(a.parent)
    assert head(a.akinator)==AK and head(a.brain)==BRAIN and head(a.model)==MODEL
    raw=a.evidence.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()=="2078f9a641fe98ec68da4b1c6105903f475d41b9"
    data=json.loads(raw)
    prior=data["causal_feature_intelligence"]["integration"]["result"]["feature"]
    assert prior["sha256"]=="df00cd7432aa1d453f2c89638115958ed5af8b56ee6c286081213b407bfaee29" and prior["train_count"]==52 and prior["test_count"]==32
    assert data["organic_learning_closure"]["next_learning"]["result"]["summary"]["local_diagnostic_gain"] is False
    a.out.mkdir(parents=True,exist_ok=True)
    child=subprocess.Popen([sys.executable,str(a.akinator/"tools/akinator_question_genesis.py"),"--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out),"--agent",AGENT],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[];started=time.monotonic_ns()
    try:
        ready=json.loads(child.stdout.readline());assert ready["ready"]==AGENT
        for case,problem,options in CASES:
            prompt=problem+" Choose one evidence request. Return ONLY its number. Options: "+json.dumps([(i,desc) for i,_,desc in options])
            request={"kind":"QUESTION","prompt":prompt}
            child.stdin.write(json.dumps(request)+"\n");child.stdin.flush()
            response=json.loads(child.stdout.readline());verify(response)
            assert response["request_sha"]==digest(request) and response["kind"]=="QUESTION" and response["agent"]==AGENT and response["pid"]==ready["pid"]
            selected=choice(response["raw"]) if response["stop"]=="EOS" else None
            query=next((q for i,q,_ in options if i==selected),None)
            row={"case":case,"request":request,"response":response,"selected":selected,"query":query,"operator_reference":EXPECTED[case],"reference_match":selected==EXPECTED[case] if selected else None}
            rows.append(row);print("EPISTEMIC_CHOICE="+canon({k:v for k,v in row.items() if k not in ("request","response")}|{"raw":response["raw"],"cpu_ns":response["cpu_ns"]}).decode(),flush=True)
    finally:
        child.stdin.close()
        try:child.wait(timeout=30)
        except subprocess.TimeoutExpired:child.kill();child.wait()
    assert child.returncode==0
    plan=seal({"schema":"janus.voice.epistemic_choice.v1","conductor":binding,"identity":ready,"prior_receipt":prior["sha256"],"rows":rows,"selected_queries":list(dict.fromkeys(x["query"] for x in rows if x["query"] is not None)),"valid_choices":sum(x["selected"] is not None for x in rows),"reference_matches":sum(x["reference_match"] is True for x in rows),"wall_ns":time.monotonic_ns()-started,"scope":"bounded operator-curated source choices, known diagnostic cases, no independent EGO or forecast calibration","weight_update":"HOLD","gs_delta":0})
    save(a.out/"choice.json",plan)
    print("EPISTEMIC_CHOICE_RESULT="+canon({k:v for k,v in plan.items() if k not in ("rows","identity")}).decode(),flush=True)
if __name__=="__main__":main()
