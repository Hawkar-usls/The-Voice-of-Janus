"""R2.9 corrective experiment: inherited negative method evidence, matched conditional CE vs full-vocabulary CE. No production admission."""
import argparse, hashlib, json, math, os, random, subprocess, sys, time
from pathlib import Path
from inferential_intelligence_r27 import canon,digest,seal,verify,head,save
from causal_curiosity_r28 import entropy

BRAIN="f40ae61237e1f97d73bd664dee13547f3361e2e6"
MODEL="890a69e7b9abd8fd0886515490b4f237ada05dcf"
CENTRAL="1c50e42edf5121f02efbc2f3fe08313460c5920a"
DEMI="b6067cf5b4a966856b7f117f5d0869016ea7bcc5"
REG="437bc65aff3df32ede89f4a197405486c6a1a8b7"
BLOB="ab7069bbd284080777379db763f4ce801c315565"
DEV_POOL=(("Janus-Demiurge",1171),("Janus-Demiurge",1155),("Janus-Demiurge",1020),("Janus-Demiurge",1019))
POOL=tuple(("Janus-Demiurge",n) for n in (1173,1172,1169,1167,1148,1147))
SEED=261211
def sha(b):return hashlib.sha256(b).hexdigest()
def conductor_binding(root):
    assert os.environ["GITHUB_REPOSITORY"]=="Hawkar-usls/Janus-Demiurge"
    def only(name):
        p=list(root.rglob(name));assert len(p)==1,name
        return json.loads(p[0].read_bytes())
    summary=only("janus-conductor-summary.json")
    state=only("JANUS_CONDUCTOR_STATE.json")
    cycle=summary["cycle_id"]
    assert summary["status"]=="PASS" and summary["final_phase"]=="COMPLETE" and summary["dispatch_count"]>=4 and summary["authority_delta"]==0
    r=only(cycle+".json")
    assert r["schema"]=="janus.demiurge.conductor_receipt.v1" and r["repository"]==os.environ["GITHUB_REPOSITORY"]
    assert r["cycle_id"]==state["last_cycle_id"]==cycle and r["final_phase"]=="COMPLETE" and r["authority_delta"]==0
    assert r["source_sha"]==state["last_source_sha"] and r["dispatch_count"]==summary["dispatch_count"]
    s=sha(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())
    assert s==state["last_receipt_sha256"]
    assert all(x["conclusion"]=="success" for x in r["child_runs"])
    return {"cycle_id":cycle,"cycle_receipt_sha256":s,"cycle_source_sha":r["source_sha"],"conductor_run":os.environ["GITHUB_RUN_ID"],"child_count":r["dispatch_count"]}

def history(path):
    raw=path.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()==BLOB
    j=json.loads(raw);assert j["version"]=="2.9.0"
    rows=[]
    r=j["inferential_intelligence"]["result"]
    assert r["run"]==48779999740
    for x in r["observed_rows"]:
        verify(x);assert x["status"]=="OBSERVED" and x["fundamentum"]["definitive_claim_permitted"]
        assert x["answer"] in ("YES","NO")
        rows.append({"repo":x["repo"],"pr":x["number"],"label":int(x["answer"]=="YES"),"source_run":r["run"],"source_sha256":x["source"]["raw_sha256"]})
    r=j["causal_curiosity"]["result"]
    assert r["run"]==48782135228
    x=r["observations"][0];assert x["id"]=="Q1" and x["status"]=="OBSERVED" and x["fundamentum"]["definitive_claim_permitted"]
    rows.append({"repo":"Janus-Demiurge","pr":1170,"label":int(x["value"]),"source_run":r["run"],"source_sha256":x["source"]["raw_sha256"]})
    assert len(rows)==5 and len({(x["repo"],x["pr"]) for x in rows})==5
    assert not {(x["repo"],x["pr"]) for x in rows}&set(POOL)
    return rows

def inherited_experience(a):
    import importlib.util
    def gitblob(path):
        b=path.read_bytes()
        return hashlib.sha1(("blob %d\0"%len(b)).encode()+b).hexdigest()
    assert head(a.custody)=="81dea3d55884c7eb5f84716f00ef55c998ded97c"
    assert head(a.journal)=="386d577d1518888b6d56159ab1f235fce2650bb4"
    root=a.custody/"research/nimb_neural_population/voice-r29-rejected/48783418405"
    mf=root/"manifest.json"
    assert gitblob(mf)=="a534ba0e9d91937eca98089095697321e0b4c4c0"
    manifest=json.loads(mf.read_bytes())
    assert manifest["decision"]=="REJECTED_NO_INHERITANCE" and not manifest["production_promotion"]
    report=root/"report.json"
    assert sha(report.read_bytes())==manifest["files"]["report.json"]["sha256"]
    old=json.loads(report.read_bytes());verify(old)
    assert old["sha256"]==manifest["result_sha256"]=="a4aad24410d2f0bf76eca54372ab606bd33aebbf68f2bcc80ee71d31237f4806"
    jp=a.journal/"research/autodidact/voice-r29/journal.jsonl"
    assert gitblob(jp)=="22e9d8c49b2d0faee19f968e353be3b60f053a1d"
    assert head(a.method)=="c6174ee45e6d113aca3b413c661047738ffdfa79"
    spec=importlib.util.spec_from_file_location("original_method",a.method/"tools/janus_autodidact_method_memory.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    events=[m.strict(line) for line in jp.read_bytes().splitlines()]
    assert len(events)==6 and m.verify_chain(events)=="c54aafd328f1d9edc9dc8eeda3cefd2eff6baae9380a15f5923a0840642203fd"
    event=events[-1]
    assert event["decision"]=="HOLD" and event["candidate"]==manifest["candidate_tensor_sha256"] and event["parent"]==manifest["parent_tensor_sha256"]
    assert event["measurements"]["result_sha256"]==old["sha256"]
    assert old["scores"]["learned"]["brier"]>old["scores"]["frozen"]["brier"]
    assert tuple((r["repo"],r["pr"]) for r in old["rows"])==DEV_POOL
    return {"negative_report":old["sha256"],"negative_tensor":event["candidate"],"parent_tensor":event["parent"],"method_event":event["event_sha256"],"custody_commit":head(a.custody),"journal_commit":head(a.journal)},old

def plan(a):
    import torch
    import torch.nn.functional as F
    from peft import PeftModel
    from peft.utils import get_peft_model_state_dict,set_peft_model_state_dict
    from safetensors.torch import load_file
    from tools import essence_v46_oracle_descendant as base
    from tools import essence_v48_recurrent_state as lineage
    from janus_model.train_registry import maat_guarded_step
    assert head(a.brain)==BRAIN and head(a.model)==MODEL and head(a.central)==CENTRAL
    binding=conductor_binding(a.parent)
    experience,old=inherited_experience(a)
    key=json.loads(a.key.read_bytes())
    assert key["resource"]["catalog_member"] and key["resource"]["paid_budget"]==0 and not key["resource"]["execution_authority"]
    assert key["copilot"]["provider_calls"]==0 and not key["copilot"]["execution_authority"]
    rows=history(a.registry)
    md=a.model/"models/gen0002";lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    torch.set_num_threads(4);torch.manual_seed(SEED)
    tk,parent=base.tokenizer_and_base({})
    model=PeftModel.from_pretrained(parent,str(md),is_trainable=True).to("cpu").eval()
    params=[p for p in model.parameters() if p.requires_grad]
    assert params and all("lora_" in k for k,p in model.named_parameters() if p.requires_grad)
    def adapter():return {k:v.detach().cpu().clone() for k,v in get_peft_model_state_dict(model).items()}
    def tensor_hash(s):
        h=hashlib.sha256()
        for k,v in sorted(s.items()):
            h.update(canon([k,str(v.dtype),list(v.shape)]))
            h.update(v.contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())
        return h.hexdigest()
    labels=[tk.encode(t,add_special_tokens=False) for t in ("NO","YES")]
    assert all(len(x)==1 for x in labels) and labels[0]!=labels[1]
    label_ids=[x[0] for x in labels]
    def ids(repo,n):
        return tk.apply_chat_template([{"role":"system","content":"Predict whether a public pull request is merged. You have no live evidence. Answer only YES or NO."},{"role":"user","content":f"Is PR {repo} #{n} merged?"}],tokenize=True,add_generation_prompt=True,return_tensors="pt")
    def logits(x):return model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False).logits[:,-1,:].float()
    @torch.no_grad()
    def forecast():
        model.eval()
        out=[]
        for repo,n in DEV_POOL+POOL:
            x=ids(repo,n);start=time.monotonic_ns();cpu=time.process_time_ns()
            z=logits(x);conditional=F.softmax(z[:,label_ids],-1)[0]
            full=F.softmax(z,-1)[0,label_ids]
            out.append({"repo":repo,"pr":n,"p":float(conditional[1]),"label_mass":float(full.sum()),"wall_ns":time.monotonic_ns()-start,"cpu_ns":time.process_time_ns()-cpu,"input_ids":x[0].tolist()})
        return out
    initial=adapter();initial_hash=tensor_hash(initial)
    assert initial_hash==experience["parent_tensor"] and initial_hash!=experience["negative_tensor"]
    frozen=forecast()
    cached=[]
    with torch.no_grad():
        for r in rows:
            x=ids(r["repo"],r["pr"]);cached.append((x,F.softmax(logits(x),-1).detach(),r["label"]))
    order=list(range(len(rows)))*2;random.Random(SEED).shuffle(order)
    a.out.mkdir(parents=True,exist_ok=True)
    arms={}
    for name in ("control","learned"):
        set_peft_model_state_dict(model,initial);assert tensor_hash(adapter())==initial_hash
        torch.manual_seed(SEED)
        opt=torch.optim.AdamW(params,lr=1e-4);model.train();model.config.use_cache=False
        losses=[];start=time.monotonic_ns()
        for i,k in enumerate(order,1):
            x,ref,y=cached[k];z=logits(x)
            if name=="control":
                ce=F.cross_entropy(z,torch.tensor([label_ids[y]]))
            else:
                # Balanced conditional label objective matches evaluated binary probability.
                # Retain the original full-distribution KL and also protect label mass.
                count=sum(r["label"]==y for r in rows)
                ce=F.cross_entropy(z[:,label_ids],torch.tensor([y]))*len(rows)/(2*count)
            kl=F.kl_div(F.log_softmax(z,-1),ref,reduction="batchmean")
            result=maat_guarded_step(model,opt,z,ce+kl,i)
            loss={"arm":name,"step":i,"source_run":rows[k]["source_run"],"ce":float(ce.detach()),"kl":float(kl.detach()),"loss":result}
            losses.append(loss);print("R29_REPAIR_STEP="+canon(loss).decode(),flush=True)
        training_ns=time.monotonic_ns()-start
        trained=adapter();trained_hash=tensor_hash(trained);assert trained_hash!=initial_hash
        outputs=forecast()
        dest=a.out/"quarantine"/name;model.save_pretrained(dest,safe_serialization=True)
        file=dest/"adapter_model.safetensors";saved=load_file(str(file));assert tensor_hash(saved)==trained_hash
        set_peft_model_state_dict(model,initial);assert tensor_hash(adapter())==initial_hash
        set_peft_model_state_dict(model,saved);assert tensor_hash(adapter())==trained_hash
        replay=forecast()
        assert all(x["p"]==y["p"] and x["label_mass"]==y["label_mass"] for x,y in zip(outputs,replay))
        set_peft_model_state_dict(model,initial);assert tensor_hash(adapter())==initial_hash
        arms[name]={"outputs":outputs,"losses":losses,"training_wall_ns":training_ns,"tensor_sha256":trained_hash,"file_sha256":sha(file.read_bytes()),"reload_exact":True}
    learned=arms["learned"]["outputs"];control=arms["control"]["outputs"]
    def dev_brier(items):
        return sum((x["p"]-r["value"])**2 for x,r in zip(items[:len(DEV_POOL)],old["rows"]))/len(DEV_POOL)
    development={"frozen":dev_brier(frozen),"control":dev_brier(control),"learned":dev_brier(learned),"empirical":old["scores"]["empirical"]["brier"],"historical_failed":old["scores"]["learned"]["brier"],"scope":"known previously observed development rows, never a blind exam"}
    training_ns=sum(x["training_wall_ns"] for x in arms.values())
    trained_hash=arms["learned"]["tensor_sha256"]
    losses=arms["learned"]["losses"]
    lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    report=seal({"schema":"janus.voice.r29.repair.precommit.v1","run":os.environ["GITHUB_RUN_ID"],"event_sha":os.environ["GITHUB_SHA"],"conductor":binding,
        "voice_code":head(Path(__file__).resolve().parents[1]),"key":key,"training_rows":rows,"frozen":frozen[len(DEV_POOL):],"learned":learned[len(DEV_POOL):],"control":control[len(DEV_POOL):],"experience":experience,"development":development,"arm_receipts":{k:{z:v for z,v in x.items() if z!="outputs"} for k,x in arms.items()},"empirical_prior":sum(r["label"] for r in rows)/len(rows),
        "losses":losses,"training_wall_ns":training_ns,"initial_tensor_sha256":initial_hash,"candidate_tensor_sha256":trained_hash,
        "candidate_file_sha256":arms["learned"]["file_sha256"],"parent_restored":True,"reload_exact":True,"observations_read":False,"production_admission":False,"gs_delta":0})
    save(a.out/"plan.json",report)
    print("R29_REPAIR_PRECOMMIT="+canon({k:v for k,v in report.items() if k not in ("key","frozen","learned","control","losses","arm_receipts")}).decode(),flush=True)

def observe(a):
    assert head(a.demi)==DEMI
    sys.path.insert(0,str(a.demi/"tools"))
    import epistemic_execution_gate as gate
    import fundamentum_truth_guard as fg
    p=json.loads(a.plan.read_bytes());verify(p)
    assert p["schema"]=="janus.voice.r29.repair.precommit.v1" and p["run"]==os.environ["GITHUB_RUN_ID"] and p["event_sha"]==os.environ["GITHUB_SHA"] and p["observations_read"] is False
    assert p["conductor"]==conductor_binding(a.parent)
    assert p["parent_restored"] and p["reload_exact"]
    a.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,(repo,n) in enumerate(POOL):
        for arm in ("frozen","learned","control"):assert (p[arm][i]["repo"],p[arm][i]["pr"])==(repo,n)
        start=time.monotonic_ns()
        try:
            raw=subprocess.check_output(["gh","api",f"repos/Hawkar-usls/{repo}/pulls/{n}"],timeout=30)
            elapsed=time.monotonic_ns()-start
            obj=json.loads(raw);assert len(raw)<=2_000_000 and obj["number"]==n and obj["base"]["repo"]["full_name"]=="Hawkar-usls/"+repo and type(obj["merged"]) is bool
            (a.out/f"source-{n}.json").write_bytes(raw)
            source={"kind":"source_receipt","origin":"github_api_read","retrieved":True,"source_locator":obj["url"],"freshness":"current","observed_value":obj["merged"],"raw_sha256":sha(raw)}
            case={"schema":gate.CASE_SCHEMA,"case_id":str(n),"claim_type":gate.CURRENT_STATE,"claim":"PR merged field at observation","claimed_value":obj["merged"],"evidence":[source]}
            c=fg.assess_commit_case({"schema":fg.COMMIT_CASE_SCHEMA,"case_id":str(n),"candidate_manifest":["api"],"witness_ledger":[{"candidate_id":"api","terminal":"retained","provenance":source,"material":True,"epistemic_case":case}],"proposed_commit_id":"api"})
            assert c["definitive_claim_permitted"]
            row={"repo":repo,"pr":n,"status":"OBSERVED","value":int(obj["merged"]),"source":source,"fundamentum":c,"api_wall_ns":elapsed,"bytes":len(raw)}
        except Exception as exc:
            row={"repo":repo,"pr":n,"status":"UNKNOWN","error":type(exc).__name__,"api_wall_ns":time.monotonic_ns()-start}
        rows.append(row)
        print("R29_REPAIR_OBS="+canon(row).decode(),flush=True)
    measured=[(i,r) for i,r in enumerate(rows) if r["status"]=="OBSERVED"]
    scores={}
    for arm in ("frozen","control","learned","empirical"):
        probs=[p[arm][i]["p"] if arm!="empirical" else p["empirical_prior"] for i in range(len(POOL))]
        scores[arm]={"brier":sum((probs[i]-r["value"])**2 for i,r in measured)/len(measured) if measured else None,"n":len(measured),"probabilities":probs,"entropy_bits":[entropy(x) for x in probs]}
    report=seal({"schema":"janus.voice.r29.repair.result.v1","run":p["run"],"plan_sha256":p["sha256"],"conductor":p["conductor"],"rows":rows,"scores":scores,"development":p["development"],"experience":p["experience"],"steps":sum(len(a["losses"]) for a in p["arm_receipts"].values()),"local_diagnostic_gain":len(measured)==len(POOL) and scores["learned"]["brier"]<min(scores[k]["brier"] for k in ("frozen","control","empirical")) and p["development"]["learned"]<min(p["development"][k] for k in ("frozen","control","empirical")),"candidate_file_sha256":p["candidate_file_sha256"],"candidate_tensor_sha256":p["candidate_tensor_sha256"],"parent_restored":p["parent_restored"],"training_wall_ns":p["training_wall_ns"],"key_plan_used":True,"key_execution_authority":False,"copilot_provider_calls":0,"native_tachyon_utility":False,"native_i0":False,"native_nimb":False,"independent_ego":False,"production_admission":False,"gs_delta":0})
    save(a.out/"report.json",report);print("R29_REPAIR_RESULT="+canon({k:v for k,v in report.items() if k!="rows"}).decode(),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["plan","observe"])
    for k in ("brain","model","central","demi","registry","parent","key","plan","out","custody","journal","method"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();plan(a) if a.mode=="plan" else observe(a)
