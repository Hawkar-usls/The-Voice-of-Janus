"""Historical feature-availability audit; no neural training or causal claim.
Target: merge within 7 days from creation, conditional on not merged at 24h.
Train cohort matured before test landmark. Reviews are historical API records,
not immutable snapshots (deletions/edits possible). No present-day status as feature.
"""
import argparse, datetime as dt, hashlib, json, os, subprocess, sys, time, math
from pathlib import Path
from predictive_curiosity_repair import conductor_binding
from inferential_intelligence_r27 import canon,seal,verify,save,head
UTC=dt.timezone.utc
D=dt.timedelta(days=1)
CUTOFF=dt.datetime(2026,12,11,tzinfo=UTC)
TRAIN_END=dt.datetime(2026,11,25,tzinfo=UTC)
TEST_START=dt.datetime(2026,12,2,tzinfo=UTC)
TRAIN_START=dt.datetime(2026,10,1,tzinfo=UTC)
REPO="Hawkar-usls/Janus-Demiurge"
DEMI="b6067cf5b4a966856b7f117f5d0869016ea7bcc5"
def date(x):return dt.datetime.fromisoformat(x.replace("Z","+00:00"))
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("parent","demi","out","registry","memory"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    binding=conductor_binding(a.parent);assert head(a.demi)==DEMI
    memory=json.loads(a.memory.read_bytes());verify(memory)
    assert memory['schema']=='janus.voice.feature_memory_route.v1' and memory['conductor']==binding
    sys.path.insert(0,str(a.demi.resolve()/"tools"))
    import epistemic_execution_gate as gate
    import fundamentum_truth_guard as fg
    raw=a.registry.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()=="e2654fd89f353fc9967f7974a144b03f22b57b07"
    prior=json.loads(raw)["organic_learning_closure"]["next_learning"]["result"]["summary"]
    assert prior["sha256"]=="2536e451a32dc7baa6a4ba63c5d6868d318375cf03b7d69d4fdfd99c449e2907" and prior["local_diagnostic_gain"] is False
    reads=[];start=time.monotonic_ns()
    def read(endpoint,name):
        t=time.monotonic_ns()
        b=subprocess.check_output(["gh","api",endpoint],timeout=35)
        assert 0<len(b)<=16_000_000
        f=a.out/name;f.write_bytes(b)
        reads.append({"path":name,"endpoint":endpoint,"sha256":sha(b),"bytes":len(b),"wall_ns":time.monotonic_ns()-t})
        return json.loads(b),reads[-1]
    def attest(row,source):
        obs={"created_at":row["created_raw"],"merged_at":row["merged_raw"]}
        evidence={"kind":"source_receipt","origin":"github_api_read","retrieved":True,
            "source_locator":"https://api.github.com/"+source["endpoint"],"freshness":"current",
            "observed_value":obs,"raw_sha256":source["sha256"]}
        case={"schema":gate.CASE_SCHEMA,"case_id":str(row["n"]),"claim_type":gate.CURRENT_STATE,
              "claim":"timestamp fields actually observed in current GitHub response; not a historical snapshot","claimed_value":obs,"evidence":[evidence]}
        c=fg.assess_commit_case({"schema":fg.COMMIT_CASE_SCHEMA,"case_id":str(row["n"]),"candidate_manifest":["api"],
                "witness_ledger":[{"candidate_id":"api","terminal":"retained","provenance":evidence,"material":True,"epistemic_case":case}],"proposed_commit_id":"api"})
        assert c["definitive_claim_permitted"]
        return c
    pool={};duplicates=0
    for page in range(1,13):
        items,source=read(f"repos/{REPO}/pulls?state=all&sort=created&direction=desc&per_page=100&page={page}",f"pulls-{page}.json")
        assert isinstance(items,list)
        for x in items:
            n=x["number"];created=date(x["created_at"])
            assert x["base"]["repo"]["full_name"]==REPO
            if n in pool:duplicates+=1;continue
            if not TRAIN_START<=created or created+7*D>CUTOFF:continue
            merged=date(x["merged_at"]) if x.get("merged_at") else None
            if merged is not None and merged<=created+D:continue
            user=x.get("user") or {}
            if type(user.get("id")) is not int:continue
            pool[n]={"n":n,"created":created.isoformat(),"landmark":(created+D).isoformat(),
                     "deadline":(created+7*D).isoformat(),"author":user["id"],
                     "created_raw":x["created_at"],"merged_raw":x.get("merged_at"),"y":int(merged is not None and merged<=created+7*D),"source":source}
        if not items or date(items[-1]["created_at"])<TRAIN_START:break
    # Selection is deterministic on dates/number, never on future y.
    eligible=sorted(pool.values(),key=lambda x:(x["created"],x["n"]))
    # Choose by creation timestamps and maturity only, not target class balance.
    test=eligible[-32:]
    train=[x for x in eligible[:-32] if test and date(x["deadline"])<date(test[0]["landmark"])][-64:]
    def finish(status,extra):
        result=seal({"schema":"janus.voice.feature_audit.v1","status":status,"conductor":binding,
            "prior_negative_receipt":prior["sha256"],"memory_receipt_sha256":memory["sha256"],"memory_source_overlap":sum(len(x["overlap_source_verified"]) for x in memory["queries"]),"memory_influence_on_feature_choice":False,"split_policy":"latest 32 eligible matured rows; earlier max64 with deadline before first test landmark","train_count":len(train),"test_count":len(test),
            "api_reads":reads,"wall_ns":time.monotonic_ns()-start,"duplicates":duplicates,
            "model_weights_changed":False,"neural_training":False,"causal_claim":False,
            "independent_ego":False,"production_admission":False,"gs_delta":0,**extra})
        save(a.out/"report.json",result)
        print("FEATURE_RESULT="+canon({k:v for k,v in result.items() if k not in ("api_reads","rows","development","forecasts")}).decode(),flush=True)
    class_counts={k:{str(y):sum(x["y"]==y for x in rows) for y in (0,1)} for k,rows in (("train",train),("test",test))}
    if len(train)<24 or len(test)<12:
        finish("HOLD_INSUFFICIENT_MATURE_COHORT",{"class_counts":class_counts,"missing_knowledge":{"kind":"MATURE_OUTCOMES","source":"future GitHub PR timestamp observations","weight_update":"HOLD"}});return
    if len({x["y"] for x in train})<2:
        finish("HOLD_SINGLE_CLASS_TRAIN",{"class_counts":class_counts,"missing_knowledge":{"kind":"CONTRASTING_TRAIN_OUTCOMES","source":"new matured PR histories under predeclared inclusion","weight_update":"HOLD"}});return
    assert max(date(x["deadline"]) for x in train)<min(date(x["landmark"]) for x in test)
    for x in train+test:
        reviews,source=read(f"repos/{REPO}/pulls/{x['n']}/reviews?per_page=100",f"reviews-{x['n']}.json")
        assert isinstance(reviews,list)
        # A full page is potentially truncated, and timestamps may be missing.
        before=[r for r in reviews if r.get("submitted_at") and date(x["created"])<=date(r["submitted_at"])<=date(x["landmark"])]
        unknown=len(reviews)==100 or any(not r.get("submitted_at") and r.get("state")!="PENDING" for r in reviews)
        x["review_seen"]=None if unknown else int(bool(before))
        x["review_source"]=source
        x["timestamp_gate"]=attest(x,x["source"])
        # Recompute label separately, not a claim of independent causal truth.
        assert x["y"]==int(x["merged_raw"] is not None and date(x["merged_raw"])<=date(x["deadline"]))
    if any(x["review_seen"] is None for x in train+test):
        finish("HOLD_UNKNOWN_REVIEW_COVERAGE",{"rows":train+test});return
    # Fixed candidate features and equal-size smoothing grids. Only historical
    # development outcomes select the feature and hyperparameters.
    feature_names=("number_only","author_history","review_timing","combined")
    grid=(2,8,32)
    def estimate(history,x,name,shrink):
        base=(sum(z["y"] for z in history)+1)/(len(history)+2)
        midpoint=sorted(z["n"] for z in history)[len(history)//2]
        def key(z):
            if name=="number_only":return int(z["n"]>=midpoint)
            if name=="author_history":return z["author"]
            if name=="review_timing":return z["review_seen"]
            if name=="combined":return (z["author"],z["review_seen"])
            raise ValueError("FEATURE")
        group=[z for z in history if key(z)==key(x)]
        return (sum(z["y"] for z in group)+shrink*base)/(len(group)+shrink)
    # Every development forecast uses only labels matured before its landmark.
    dev=[]
    for x in train:
        hist=[z for z in train if date(z["deadline"])<date(x["landmark"])]
        if len(hist)<12 or len({z["y"] for z in hist})<2:continue
        dev.append({"n":x["n"],"y":x["y"],"history_count":len(hist),
            "p":{name:{str(k):estimate(hist,x,name,k) for k in grid} for name in feature_names}})
    if len(dev)<12 or len({x["y"] for x in dev})<2:
        finish("HOLD_INSUFFICIENT_DEVELOPMENT_CONTRAST",{"rows":train+test,"class_counts":class_counts,"development_count":len(dev),"development_positive":sum(x["y"] for x in dev),"missing_knowledge":{"kind":"MATURE_CONTRASTING_DEVELOPMENT_OUTCOMES","source":"time-ordered GitHub PR history","weight_update":"HOLD"}});return
    def dev_loss(name,k):return sum((x["p"][name][str(k)]-x["y"])**2 for x in dev)/len(dev)
    candidates={name:{str(k):dev_loss(name,k) for k in grid} for name in feature_names}
    acquired=min(feature_names[1:],key=lambda name:(dev_loss(name,8),name))
    k_base=min(grid,key=lambda k:(dev_loss("number_only",k),k))
    k_acq=min(grid,key=lambda k:(dev_loss(acquired,k),k))
    dev_gain=dev_loss("number_only",8)-dev_loss(acquired,8)
    dev_opt=dev_loss("number_only",8)-dev_loss("number_only",k_base)
    # These are estimator parameters, never ESSENCE neural weights.
    plan={"feature":acquired,"baseline_shrink":8,"optimized_baseline_shrink":k_base,"optimized_acquired_shrink":k_acq,
          "development_scores":candidates,"development_count":len(dev),"development_positive":sum(x["y"] for x in dev),
          "development_gain_knowledge":dev_gain,"development_gain_optimization":dev_opt,
          "candidate_action":"ACQUIRE_FEATURE" if dev_gain>max(0,dev_opt) else ("OPTIMIZE_ESTIMATOR" if dev_opt>0 else "ACQUIRE_DIFFERENT_EVIDENCE_OR_ABSTAIN"),
          "feature_source":"GitHub PR listing" if acquired=="author_history" else "GitHub PR reviews before 24h landmark plus listing as required",
          "memory_role":"source-bound context availability only, not proof of feature selection","neural_weight_update":"HOLD_PENDING_INDEPENDENT_EGO_AND_MATCHED_NEURAL_TRIAL"}
    save(a.out/"development-decision.json",seal(plan))
    print("FEATURE_DEVELOPMENT_DECISION="+canon(plan).decode(),flush=True)
    base=(sum(x["y"] for x in train)+1)/(len(train)+2)
    arms={"A":("number_only",8),"B":("number_only",k_base),"C":(acquired,8),"D":(acquired,k_acq)}
    forecasts=[{"n":x["n"],"empirical":base,**{name:estimate(train,x,*spec) for name,spec in arms.items()}} for x in test]
    scores={k:sum((p[k]-x["y"])**2 for p,x in zip(forecasts,test))/len(test) for k in ("empirical",*arms)}
    per_class={str(y):{k:(sum((p[k]-y)**2 for p,x in zip(forecasts,test) if x["y"]==y)/class_counts["test"][str(y)] if class_counts["test"][str(y)] else None) for k in scores} for y in (0,1)}
    contrast=len({x["y"] for x in test})==2
    gains={"knowledge":scores["A"]-scores["C"],"optimization":scores["A"]-scores["B"],"synergy":scores["B"]+scores["C"]-scores["A"]-scores["D"]}
    status="OBSERVED_MATCHED_ESTIMATOR_DIAGNOSTIC" if contrast else "HOLD_SINGLE_CLASS_TEST_DESCRIPTIVE_ONLY"
    finish(status,{"rows":train+test,"forecasts":forecasts,"scores":scores,"per_class":per_class,"class_counts":class_counts,"development":dev,"decision_pre_test_scoring":plan,"gains":gains,"knowledge_better_than_optimization_diagnostic":contrast and gains["knowledge"]>max(0,gains["optimization"]) and scores["C"]<scores["empirical"],"prediction_scope":"retrospective observed labels in same process; no independent precommit, possible review edits/deletion; selection from fixed feature menu, no neural optimizer comparison","feature_admission":False,"missing_knowledge":{"kind":"INDEPENDENT_PROSPECTIVE_EVIDENCE" if contrast else "CONTRASTING_TEST_OUTCOMES","source":"timestamped GitHub PR snapshots before outcomes","weight_update":"HOLD"}})
if __name__=="__main__":main()
