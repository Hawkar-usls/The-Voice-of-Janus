"""R2.7: original AKINATOR worker asks/forecasts; independently read real PR state.
Operator bounded query grammar, no model-directed network access.
"""
import argparse, hashlib, importlib.util, json, os, re, subprocess, sys
from pathlib import Path

AK="41dfe22e527af0c627868dd779b9f4801c96cacf"
BRAIN="f40ae61237e1f97d73bd664dee13547f3361e2e6"
MODEL="890a69e7b9abd8fd0886515490b4f237ada05dcf"
DEMI="b6067cf5b4a966856b7f117f5d0869016ea7bcc5"
TACH="4ec27dd529b2be16dec245da26d16c0c627f78ef"
TACH_BLOB="07d70520718044199694670605484ca417d93649"
TARGETS=(("Janus-Demiurge",969),("Janus-Demiurge",1153),("-Terminal-for-Janus",99),("Janus-Demiurge",1003))
AGENT="SCOUT_VOICE_13"

def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(o):return hashlib.sha256(canon(o)).hexdigest()
def seal(o):return dict(o,sha256=digest(o))
def verify(o):assert o["sha256"]==digest({k:v for k,v in o.items() if k!="sha256"})
def head(p):return subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(canon(obj))
def expected_question(repo,n):return f"Is PR {repo} #{n} merged?"
def valid_question(raw,repo,n):return raw.strip()==expected_question(repo,n)
def plan(a):
    assert head(a.akinator)==AK and head(a.brain)==BRAIN and head(a.model)==MODEL
    script=a.akinator/"tools/akinator_question_genesis.py"
    p=subprocess.Popen([sys.executable,str(script),"--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out.parent),"--agent",AGENT],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        ready=json.loads(p.stdout.readline());assert ready["ready"]==AGENT
        def call(kind,prompt):
            request={"kind":kind,"prompt":prompt}
            p.stdin.write(json.dumps(request)+"\n");p.stdin.flush()
            result=json.loads(p.stdout.readline());verify(result)
            assert result["request_sha"]==digest(request) and result["kind"]==kind
            assert result["agent"]==AGENT and result["pid"]==ready["pid"]
            return {"request":request,"generation":result}
        for repo,n in TARGETS:
            # Unknown current state; no answers are fetched in the planning job.
            q=call("QUESTION",f"The current merge state of a real integration pull request is unknown in this turn. Ask exactly one checkable question in this grammar: Is PR <repository> #<number> merged? Repository: {repo}; number: {n}. Return the question only.")
            raw=q["generation"]["raw"]
            valid=valid_question(raw,repo,n) and q["generation"]["stop"]=="EOS"
            f=call("FORECAST",f"Prior observation is unavailable. For the following bounded question, predict YES or NO, or UNKNOWN if evidence is insufficient. Return one code only. Question: {raw}")
            prediction=f["generation"]["raw"].strip()
            row=seal({"repo":repo,"number":n,"question":q,"forecast":f,"question_valid":valid,
                "prediction":prediction if prediction in ("YES","NO","UNKNOWN") else None,
                "baseline_question":expected_question(repo,n)})
            rows.append(row)
            print("R27_PLAN="+canon(row).decode(),flush=True)
    finally:
        p.stdin.close()
        try:p.wait(timeout=30)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    assert p.returncode==0
    receipt=seal({"schema":"janus.voice.r27.inquiry_plan.v1","run":os.environ["GITHUB_RUN_ID"],
        "source":os.environ["GITHUB_SHA"],"identity":ready,"rows":rows,"observations_read":False,
        "authority_delta":0})
    save(a.out,receipt)
    print("R27_PLAN_SHA="+receipt["sha256"],flush=True)

def observe(a):
    assert head(a.demi)==DEMI and head(a.tachyon)==TACH
    raw=(a.tachyon/"research/tachyon/chronos_native_r20.py").read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()==TACH_BLOB
    spec=importlib.util.spec_from_file_location("historical_tachyon",a.tachyon/"research/tachyon/chronos_native_r20.py")
    tach=importlib.util.module_from_spec(spec);spec.loader.exec_module(tach)
    sys.path.insert(0,str(a.demi/"tools"))
    import epistemic_execution_gate as gate
    import fundamentum_truth_guard as fg
    plan=json.loads(a.plan.read_bytes());verify(plan)
    assert plan["schema"]=="janus.voice.r27.inquiry_plan.v1" and plan["run"]==os.environ["GITHUB_RUN_ID"] and plan["source"]==os.environ["GITHUB_SHA"]
    assert plan["observations_read"] is False
    assert tuple((r["repo"],r["number"]) for r in plan["rows"])==TARGETS
    predictor=tach.Predictor("symbiosis")
    prior=None;rows=[]
    a.out.mkdir(parents=True,exist_ok=True)
    for i,r in enumerate(plan["rows"]):
        verify(r);repo,n=TARGETS[i]
        valid=valid_question(r["question"]["generation"]["raw"],repo,n) and r["question"]["generation"]["stop"]=="EOS"
        assert valid==r["question_valid"]
        # Persist TACHYON prediction before each actual observation, no lookahead.
        pre=seal({"plan_sha256":plan["sha256"],"ordinal":i,"question_sha256":r["sha256"],
                  "historical_tachyon_prediction":prior,"binary_stream_only":True})
        save(a.out/f"{i}-precommit.json",pre)
        try:
            raw=subprocess.check_output(["gh","api",f"repos/Hawkar-usls/{repo}/pulls/{n}"],timeout=30)
            assert len(raw)<=2_000_000
            obj=json.loads(raw)
            assert obj["number"]==n and obj["base"]["repo"]["full_name"]==f"Hawkar-usls/{repo}"
            assert type(obj["merged"]) is bool
            (a.out/f"{i}-source.json").write_bytes(raw)
            observed=obj["merged"]
            # Source receipt establishes only the PR API field at read time.
            source={"kind":"source_receipt","origin":"github_api_read","retrieved":True,
                "source_locator":obj["url"],"freshness":"current","observed_value":observed,
                "raw_sha256":hashlib.sha256(raw).hexdigest()}
            case={"schema":gate.CASE_SCHEMA,"case_id":str(i),"claim_type":gate.CURRENT_STATE,
                "claim":"GitHub pull request merged field at observation","claimed_value":observed,"evidence":[source]}
            result=gate.assess_case(case)
            commit=fg.assess_commit_case({"schema":fg.COMMIT_CASE_SCHEMA,"case_id":str(i),"candidate_manifest":["api"],
                "witness_ledger":[{"candidate_id":"api","terminal":"retained","provenance":source,"material":True,"epistemic_case":case}],"proposed_commit_id":"api"})
            assert commit["definitive_claim_permitted"]
            answer="YES" if observed else "NO"
            row={"status":"OBSERVED","source":source,"gate":result,"fundamentum":commit,"answer":answer,
                 "neural_question_resolved":valid,"neural_forecast_correct":r["prediction"]==answer if valid and r["prediction"] in ("YES","NO") else None,
                 "tachyon_correct":prior==int(observed) if prior in (0,1) else None}
            prior=predictor.observe(int(observed))
        except Exception as exc:
            row={"status":"UNKNOWN","error":type(exc).__name__,"answer":None,"neural_question_resolved":False,"neural_forecast_correct":None,"tachyon_correct":None}
            prior=None;predictor=tach.Predictor("symbiosis")
        row=seal(dict(row,repo=repo,number=n,plan_row_sha256=r["sha256"],precommit_sha256=pre["sha256"]))
        rows.append(row)
        print("R27_OBS="+canon(row).decode(),flush=True)
    report=seal({"schema":"janus.voice.r27.inference_observation.v1","run":plan["run"],
        "plan_sha256":plan["sha256"],"rows":rows,
        "baseline_observed":sum(x["status"]=="OBSERVED" for x in rows),
        "neural_questions_resolved":sum(x["neural_question_resolved"] for x in rows),
        "forecast_scored":sum(x["neural_forecast_correct"] is not None for x in rows),
        "forecast_correct":sum(x["neural_forecast_correct"] is True for x in rows),
        "tachyon_scored":sum(x["tachyon_correct"] is not None for x in rows),
        "tachyon_correct":sum(x["tachyon_correct"] is True for x in rows),
        "i0_adapter_used":False,"independent_ego":False,"training":False,"production_admission":False,"gs_delta":0})
    save(a.out/"report.json",report)
    print("R27_RESULT="+canon({k:v for k,v in report.items() if k!="rows"}).decode(),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["plan","observe"])
    for k in ("akinator","brain","model","demi","tachyon","plan","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();plan(a) if a.mode=="plan" else observe(a)
