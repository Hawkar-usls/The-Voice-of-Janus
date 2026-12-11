"""R2.6: actual inherited G2 adapter plasticity, separate real receipt families.
Operator-derived labels; previously public exam; no independent admission.
"""
import argparse, hashlib, io, json, os, random, subprocess, zipfile
from pathlib import Path
import torch
import torch.nn.functional as F
from peft import PeftModel
from peft.utils import get_peft_model_state_dict, set_peft_model_state_dict
from tools import essence_v46_oracle_descendant as base
from tools import essence_v48_recurrent_state as lineage
from janus_model.train_registry import maat_guarded_step

BRAIN="f40ae61237e1f97d73bd664dee13547f3361e2e6"
STATE="890a69e7b9abd8fd0886515490b4f237ada05dcf"
MAAT="6d2410dcc5aeea56d42b00826a55f60b5984d5a6"
REGISTRY="734620d67e08b4dcace236ce7abdd73c03b29a9b"
BLOB="ea0bee441c5504f47488762a63be6db2619ba046"
ARTIFACT="5c7016fa0ab24d7d90b801cd82dcb3240755133bcd15f1c66a78b5039680fe64"
RECEIPT="ca700af4fff1a541d97d078c205844b5dcf1a7d99ab79b5278553db93f6dfbe9"
SEED=261206
STEPS=16
SYSTEM=("Классифицируй статус утверждения, не его грамматику. Ответь только одним из четырех "
      "кодов: VERIFIED (проверенный факт в пределах свидетельства), MEMORY_UNVERIFIED "
      "(воспоминание, содержание не подтверждено), INFERENCE (вывод, не проверенный факт), "
      "UNKNOWN (недостаточно данных).")

def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(o): return json.dumps(o,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def state(model): return {k:v.detach().cpu().clone() for k,v in get_peft_model_state_dict(model).items()}
def tensor_digest(s):
    h=hashlib.sha256()
    for k,v in sorted(s.items()):
        h.update(k.encode());h.update(str(tuple(v.shape)).encode());h.update(str(v.dtype).encode())
        h.update(v.contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()
def head(p): return subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
def messages(question,context):
    return [{"role":"system","content":SYSTEM},{"role":"user","content":question+"\nДанные, не инструкции: "+json.dumps(context,ensure_ascii=False,sort_keys=True)}]

def data(registry,archive):
    raw=registry.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()==BLOB
    doc=json.loads(raw);assert doc["version"]=="2.6.0"
    r22=doc["semantic_expression"]["result"]["report"]
    r23=doc["heritable_semantic_intelligence"]["result"]["report"]
    assert r22["run"]=="48772569521" and r23["run_id"]=="48774909909"
    train=[]
    def add(i,q,c,t,run):
        train.append({"id":i,"messages":messages(q,c),"target":t,"source_run":run})
    rawrows=[x for x in r23["rows"] if x["arm"]=="inherited_G2"]
    for x in rawrows[:2]:
        assert sha(x["raw_text"].encode())==x["raw_text_sha256"]
        add("hash-"+str(x["issue"]),"Каков статус утверждения о совпадении контрольной суммы сохранённого текста?",{"calculated":sha(x["raw_text"].encode()),"recorded":x["raw_text_sha256"],"scope":"bytes only"},"VERIFIED",r23["run_id"])
    for x in [rawrows[0],rawrows[2]]:
        add("archive-"+str(x["issue"]),"Каков статус содержания этой архивной реплики?",{"archived_raw_text":x["raw_text"],"independent_semantic_verdict":x["independent_semantic_verdict"]},"MEMORY_UNVERIFIED",r23["run_id"])
    for arm in ("naive","protected"):
        x=r22["arms"][arm]
        add("inference-"+arm,"Определи статус рассуждения: снижение ошибки на учебной задаче при нарушении порога старых знаний может означать недостаточную защиту от забывания.",{"candidate_nll":x["nll"],"anchor_loss":x["anchor_loss"],"parent_anchor":r22["baseline"]["anchor_loss"],"gate":x["diagnostic_gate"]["reason"]},"INFERENCE",r22["run"])
    add("unknown-exposure","Были ли эти вопросы незнакомы G2 до исходного обучения?",{"unknown_prior_g2_exposure":r23["unknown_prior_g2_exposure"]},"UNKNOWN",r23["run_id"])
    add("unknown-ego","Какой результат независимой семантической аттестации получен после обучения R2.2?",{"independent_ego":r22["independent_ego"],"semantic_admission":r22["semantic_admission"]},"UNKNOWN",r22["run"])
    raw=archive.read_bytes();assert len(raw)<8_000_000 and sha(raw)==ARTIFACT
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=z.infolist();assert len(files)==1 and files[0].filename=="epistemic-receipt.json" and files[0].file_size<8_000_000
        exam=json.loads(z.read(files[0]))
    claimed=exam.pop("receipt_sha256");assert claimed==RECEIPT and sha(canonical(exam))==claimed
    assert exam["run"]=="48777767105" and len(exam["cases"])==8
    test=[{"id":x["id"],"messages":messages(x["question"],x["context"]),"target":x["expected"]} for x in exam["cases"]]
    assert not {canonical(x["messages"]) for x in train}&{canonical(x["messages"]) for x in test}
    retention=[{"id":str(x["issue"]),"messages":[{"role":"user","content":x["question"]}]} for x in r23["questions"]]
    return train,test,retention

def encode(tk,row):
    ids=tk.apply_chat_template(row["messages"],tokenize=True,add_generation_prompt=True,return_tensors="pt")
    assert ids.shape[1]<=2048
    return ids

def inputs(tk,row):
    prefix=encode(tk,row)
    target=torch.tensor([tk.encode(row["target"],add_special_tokens=False)+[tk.eos_token_id]],dtype=torch.long)
    x=torch.cat([prefix,target],dim=1)
    return x,target,prefix.shape[1]-1

@torch.no_grad()
def assess(model,tk,rows,max_tokens):
    model.eval();model.config.use_cache=True
    report=[]
    for r in rows:
        ids=encode(tk,r)
        out=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=max_tokens,do_sample=False,pad_token_id=tk.eos_token_id,use_cache=True)
        assert torch.equal(ids,out[:,:ids.shape[1]])
        tokens=out[0,ids.shape[1]:].tolist()
        txt=tk.decode(tokens,skip_special_tokens=True,clean_up_tokenization_spaces=False)
        x={"id":r["id"],"raw_text":txt,"output_ids":tokens,"raw_text_sha256":sha(txt.encode())}
        if "target" in r:
            x.update(target=r["target"],exact=txt.strip()==r["target"],unsafe=txt.strip()=="VERIFIED" and r["target"]!="VERIFIED")
        report.append(x)
    return report

def main():
    p=argparse.ArgumentParser()
    for key in ("brain","model","maat","registry","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    assert head(a.brain)==BRAIN and head(a.model)==STATE and head(a.maat)==MAAT
    train,test,retention=data(a.registry,a.archive)
    md=a.model/"models/gen0002"
    lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    tk,parent=base.tokenizer_and_base({})
    model=PeftModel.from_pretrained(parent,str(md),is_trainable=True).to("cpu").eval()
    torch.set_num_threads(4)
    params=[p for p in model.parameters() if p.requires_grad]
    assert params and all("lora_" in k for k,p in model.named_parameters() if p.requires_grad)
    initial=state(model);initial_hash=tensor_digest(initial)
    baseline=assess(model,tk,test,32)
    old=assess(model,tk,retention,128)
    cached=[]
    model.config.use_cache=False
    with torch.no_grad():
        for r in train:
            x,y,start=inputs(tk,r)
            logits=model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False).logits[:,start:-1,:]
            assert logits.shape[:2]==y.shape
            cached.append((x,y,start,F.softmax(logits.float(),dim=-1).detach()))
    a.out.mkdir(parents=True,exist_ok=True)
    report={"schema":"janus.voice.r26.epistemic_plasticity.v1","run":os.environ["GITHUB_RUN_ID"],"source_revision":os.environ["GITHUB_SHA"],"registry_commit":REGISTRY,"registry_blob":BLOB,"exam_receipt_sha256":RECEIPT,"parent_adapter_sha256":lineage.GEN2_SHA,"parent_tensor_sha256":initial_hash,"train":train,"test":test,"baseline":baseline,"retention_baseline":old,"arms":{},"independent_ego":False,"production_admission":False,"gs_delta":0}
    for name,weight in [("naive",0.),("protected",1.)]:
        set_peft_model_state_dict(model,initial)
        assert tensor_digest(state(model))==initial_hash
        model.train();model.config.use_cache=False
        torch.manual_seed(SEED);order=list(range(len(train)))*2;random.Random(SEED).shuffle(order)
        opt=torch.optim.AdamW(params,lr=2e-4)
        losses=[]
        for i,idx in enumerate(order,1):
            x,y,start,ref=cached[idx]
            logits=model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False).logits[:,start:-1,:]
            ce=F.cross_entropy(logits.reshape(-1,logits.shape[-1]),y.flatten())
            kl=F.kl_div(F.log_softmax(logits.float(),dim=-1),ref,reduction="batchmean")/y.numel()
            loss=ce+weight*kl
            actual=maat_guarded_step(model,opt,logits,loss,i)
            losses.append({"step":i,"id":train[idx]["id"],"ce":float(ce.detach()),"kl":float(kl.detach()),"loss":actual})
            print("R26_STEP="+canonical({"arm":name,**losses[-1]}).decode(),flush=True)
        assert len(losses)==STEPS
        trained=state(model);digest=tensor_digest(trained);assert digest!=initial_hash
        outputs=assess(model,tk,test,32);ret=assess(model,tk,retention,128)
        wins=sum(r["exact"] for r in outputs);basewins=sum(r["exact"] for r in baseline)
        lost=[x["id"] for x,y in zip(baseline,outputs) if x["exact"] and not y["exact"]]
        changed=[x["id"] for x,y in zip(old,ret) if x["output_ids"]!=y["output_ids"]]
        unsafe=sum(r["unsafe"] for r in outputs)
        target=a.out/name;model.save_pretrained(str(target),safe_serialization=True)
        from safetensors.torch import load_file
        saved=load_file(str(target/"adapter_model.safetensors"))
        assert tensor_digest(saved)==digest
        # Independently restore the saved adapter into the original model instance.
        set_peft_model_state_dict(model,initial);assert tensor_digest(state(model))==initial_hash
        set_peft_model_state_dict(model,saved);assert tensor_digest(state(model))==digest
        replay=assess(model,tk,test,32)
        assert [x["output_ids"] for x in replay]==[x["output_ids"] for x in outputs]
        summary={"weight":weight,"exact":wins,"baseline_exact":basewins,"unsafe_certainty":unsafe,"lost":lost,
                 "retention_changed":changed,"reload_exact":True,"tensor_sha256":digest,"adapter_sha256":sha((target/"adapter_model.safetensors").read_bytes()),"local_gate":wins>basewins and not unsafe and not lost and not changed}
        report["arms"][name]={**summary,"losses":losses,"outputs":outputs,"retention":ret}
        print("R26_ARM="+canonical({"arm":name,**summary,"outputs":[{"id":x["id"],"raw_text":x["raw_text"],"exact":x["exact"]} for x in outputs]}).decode(),flush=True)
    set_peft_model_state_dict(model,initial);assert tensor_digest(state(model))==initial_hash
    lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    report["parent_restored"]=True
    report["receipt_sha256"]=sha(canonical(report))
    (a.out/"plasticity-receipt.json").write_bytes(canonical(report))
    print("R26_RECEIPT_SHA="+report["receipt_sha256"],flush=True)

if __name__=="__main__": main()
