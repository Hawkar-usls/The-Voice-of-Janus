"""R2.8 bounded information acquisition: original Scout, actual PR evidence.

Model-reported probabilities are uncalibrated. Binary field resolution is
not causal discovery, and a fixed menu is not autonomous goal creation.
"""
import argparse, hashlib, json, math, os, re, subprocess, sys, time
from pathlib import Path
from inferential_intelligence_r27 import AK,BRAIN,MODEL,DEMI,AGENT,canon,digest,seal,verify,head,save

POOL=(("Q1","Janus-Demiurge",1170),("Q2","Janus-Demiurge",1171),
      ("Q3","Janus-Demiurge",1155),("Q4","Janus-Demiurge",1020))

def entropy(p):
    return -sum(x*math.log2(x) for x in (p,1-p) if x>0)

def probability(raw):
    m=re.fullmatch(r"(100|[0-9]{1,2})\s*%?",raw.strip())
    return int(m.group(1))/100 if m else None

def selection(rows):
    if any(r["p"] is None for r in rows):
        return None,"HOLD_MALFORMED_FORECAST"
    best=max(r["score"] for r in rows)
    winners=[r["id"] for r in rows if abs(r["score"]-best)<1e-12]
    if len(winners)!=1:
        return None,"HOLD_TIED_SCORES"
    return winners[0],"UNIQUE_ENTROPY_CHOICE"

def plan(a):
    assert head(a.akinator)==AK and head(a.brain)==BRAIN and head(a.model)==MODEL
    start=time.monotonic_ns()
    p=subprocess.Popen([sys.executable,str(a.akinator/"tools/akinator_question_genesis.py"),
        "--brain",str(a.brain),"--model",str(a.model),"--out",str(a.out.parent),
        "--agent",AGENT],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    rows=[]
    try:
        identity=json.loads(p.stdout.readline());assert identity["ready"]==AGENT
        for ident,repo,n in POOL:
            request={"kind":"FORECAST","prompt":f"Without reading GitHub, estimate your subjective probability that PR {repo} #{n} is currently merged. You have no observations. Return only one integer from 0 to 100 (50 means complete binary uncertainty)."}
            p.stdin.write(json.dumps(request)+"\n");p.stdin.flush()
            raw=json.loads(p.stdout.readline());verify(raw)
            assert raw["request_sha"]==digest(request) and raw["pid"]==identity["pid"] and raw["agent"]==AGENT and raw["kind"]=="FORECAST"
            prob=probability(raw["raw"]) if raw["stop"]=="EOS" else None
            row=seal({"id":ident,"repo":repo,"pr":n,"request":request,"generation":raw,
                "p":prob,"estimated_cost_requests":1,"score":entropy(prob) if prob is not None else None})
            rows.append(row)
            print("R28_PRIOR="+canon({k:v for k,v in row.items() if k!="generation"}|{"raw":raw["raw"],"cpu_ns":raw["cpu_ns"]}).decode(),flush=True)
    finally:
        p.stdin.close()
        try:p.wait(timeout=30)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    assert p.returncode==0
    chosen,status=selection(rows)
    receipt=seal({"schema":"janus.voice.r28.plan.v1","run":os.environ["GITHUB_RUN_ID"],"source":os.environ["GITHUB_SHA"],
        "identity":identity,"rows":rows,"adaptive":chosen,"selection_status":status,
        "fixed":POOL[0][0],"budget_per_policy_requests":1,"observations_read":False,
        "planning_wall_ns":time.monotonic_ns()-start,"neural_cpu_ns":sum(r["generation"]["cpu_ns"] for r in rows),
        "probabilities_calibrated":False,"authority_delta":0})
    save(a.out,receipt)
    print("R28_PLAN="+canon({k:v for k,v in receipt.items() if k not in ("rows","identity")}).decode(),flush=True)

def observe(a):
    assert head(a.demi)==DEMI
    sys.path.insert(0,str(a.demi/"tools"))
    import epistemic_execution_gate as gate
    import fundamentum_truth_guard as fg
    plan=json.loads(a.plan.read_bytes());verify(plan)
    assert plan["schema"]=="janus.voice.r28.plan.v1" and plan["run"]==os.environ["GITHUB_RUN_ID"] and plan["source"]==os.environ["GITHUB_SHA"]
    assert plan["observations_read"] is False and plan["budget_per_policy_requests"]==1
    assert tuple((r["id"],r["repo"],r["pr"]) for r in plan["rows"])==POOL
    for r in plan["rows"]:
        verify(r);verify(r["generation"])
        assert r["generation"]["request_sha"]==digest(r["request"])
        prob=probability(r["generation"]["raw"]) if r["generation"]["stop"]=="EOS" else None
        assert r["p"]==prob and r["score"]==(entropy(prob) if prob is not None else None) and r["estimated_cost_requests"]==1
    chosen,status=selection(plan["rows"])
    assert (chosen,status)==(plan["adaptive"],plan["selection_status"]) and plan["fixed"]==POOL[0][0]
    # Read only the union of selected queries; no counterfactual status reads.
    wanted={plan["fixed"]} | ({chosen} if chosen else set())
    observations={}
    a.out.mkdir(parents=True,exist_ok=True)
    for r in plan["rows"]:
        ident=r["id"]
        if ident not in wanted:continue
        start=time.monotonic_ns()
        try:
            raw=subprocess.check_output(["gh","api",f"repos/Hawkar-usls/{r['repo']}/pulls/{r['pr']}"],timeout=30)
            elapsed=time.monotonic_ns()-start
            assert len(raw)<=2_000_000
            obj=json.loads(raw)
            assert obj["number"]==r["pr"] and obj["base"]["repo"]["full_name"]=="Hawkar-usls/"+r["repo"] and type(obj["merged"]) is bool
            (a.out/(ident+"-source.json")).write_bytes(raw)
            observed=obj["merged"]
            source={"kind":"source_receipt","origin":"github_api_read","retrieved":True,"source_locator":obj["url"],
                "freshness":"current","observed_value":observed,"raw_sha256":hashlib.sha256(raw).hexdigest()}
            case={"schema":gate.CASE_SCHEMA,"case_id":ident,"claim_type":gate.CURRENT_STATE,
                "claim":"PR merged API field at read time","claimed_value":observed,"evidence":[source]}
            result=gate.assess_case(case)
            commitment=fg.assess_commit_case({"schema":fg.COMMIT_CASE_SCHEMA,"case_id":ident,"candidate_manifest":["api"],
                "witness_ledger":[{"candidate_id":"api","terminal":"retained","provenance":source,"material":True,"epistemic_case":case}],"proposed_commit_id":"api"})
            assert commitment["definitive_claim_permitted"]
            row={"status":"OBSERVED","value":observed,"source":source,"gate":result,"fundamentum":commitment,
                 "wall_ns":elapsed,"bytes":len(raw),"requests_attempted":1,
                 "subjective_prior_entropy_resolved_bits":r["score"],
                 "brier":(r["p"]-int(observed))**2 if r["p"] is not None else None}
        except Exception as e:
            row={"status":"UNKNOWN","error":type(e).__name__,"wall_ns":time.monotonic_ns()-start,
                 "requests_attempted":1,"subjective_prior_entropy_resolved_bits":None,"brier":None}
        observations[ident]=seal(row)
        print("R28_OBS="+canon({"id":ident,**row}).decode(),flush=True)
    fixed=observations[plan["fixed"]]
    adaptive=observations.get(chosen)
    # One pilot cannot establish better utility; entropy advantage is a ranking proxy.
    report=seal({"schema":"janus.voice.r28.receipt.v1","run":plan["run"],"plan_sha256":plan["sha256"],
        "adaptive_id":chosen,"fixed_id":plan["fixed"],"selection_status":status,
        "observations":observations,"actual_requests":len(observations),
        "adaptive_resolved":bool(adaptive and adaptive["status"]=="OBSERVED"),
        "fixed_resolved":fixed["status"]=="OBSERVED","same_choice":chosen==plan["fixed"],
        "entropy_proxy_delta_bits":adaptive["subjective_prior_entropy_resolved_bits"]-fixed["subjective_prior_entropy_resolved_bits"] if adaptive and adaptive["subjective_prior_entropy_resolved_bits"] is not None and fixed["subjective_prior_entropy_resolved_bits"] is not None else None,
        "planning_wall_ns":plan["planning_wall_ns"],"neural_cpu_ns":plan["neural_cpu_ns"],
        "cost_predictor_verified":False,"i0_native_meter":False,"key_route_verified":False,
        "independent_ego":False,"native_conductor":False,"training":False,"production_admission":False,"gs_delta":0})
    save(a.out/"report.json",report)
    print("R28_RESULT="+canon({k:v for k,v in report.items() if k!="observations"}).decode(),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["plan","observe"])
    for k in ("akinator","brain","model","demi","plan","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();plan(a) if a.mode=="plan" else observe(a)
