"""VOICE R2.2 bounded protected learning on archived real owner decisions.

The supervised task is first archived selected label, not the owner's full
answer or free dialogue. No fabricated questions, labels or teacher output.
"""
import argparse
import copy
import hashlib
import json
import os
import random
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

from native_text_guard import generate_utf8
from janus_model.model import ByteTokenizer
from janus_model.train_registry import (load_checkpoint, save_checkpoint,
    maat_guarded_step, eval_loss, tokens, promotion_gate)
from janus_model.eval_contract import DEFAULT_ANCHOR, EVAL_BATCHES, EVAL_BATCH_SIZE

PARENT = "06d7e6228ca9aef2dc58eb55fe1c805aa3b66e4f8fb90b0e946ce6af47b1a662"
BLOB = "1362e1d1a36cd1763f5b3bd6c72eb001d4a96673"
SEED = 20261211
STEPS = 96
TEST_Q = {30, 34, 38, 42, 46, 51}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def tensor_hash(model):
    h = hashlib.sha256()
    for name, v in sorted(model.state_dict().items()):
        h.update(name.encode())
        h.update(str(v.dtype).encode())
        h.update(str(tuple(v.shape)).encode())
        h.update(bytes(v.detach().cpu().contiguous().reshape(-1).view(torch.uint8).tolist()))
    return h.hexdigest()


def read_rows(path):
    raw = path.read_bytes()
    assert hashlib.sha1(("blob %d\0" % len(raw)).encode()+raw).hexdigest() == BLOB
    doc = json.loads(raw)
    assert doc["schema"] == "janus.akinator.owner_architecture_decisions.v1"
    rows = []
    for d in doc["decisions"]:
        if d["status"] != "EXPLICIT_SELECTION":
            continue
        q, topic, target = d["q"], d["topic"], d["selected"][0]
        prefix = ByteTokenizer.encode("Q:"+topic+"\nJANUS:", bos=True)
        answer = ByteTokenizer.encode(target, eos=True)
        assert len(prefix)+len(answer)-1 <= 128
        rows.append({"q":q,"topic":topic,"target":target,"prefix":prefix,"answer":answer})
    assert len(rows)==24 and len({r["q"] for r in rows})==24
    return [r for r in rows if r["q"] not in TEST_Q], [r for r in rows if r["q"] in TEST_Q]


def batch(rows):
    seq = [r["prefix"]+r["answer"] for r in rows]
    width = max(map(len, seq))-1
    x = torch.full((len(rows),width), 257, dtype=torch.long)
    y = torch.full((len(rows),width), -100, dtype=torch.long)
    valid = torch.zeros((len(rows),width),dtype=torch.bool)
    for i,(r,s) in enumerate(zip(rows,seq)):
        x[i,:len(s)-1] = torch.tensor(s[:-1])
        start = len(r["prefix"])-1
        y[i,start:len(s)-1] = torch.tensor(r["answer"])
        valid[i,:len(s)-1] = True
    return x,y,valid


def train(parent, rows, weight):
    model = copy.deepcopy(parent)
    model.train()
    opt = torch.optim.AdamW(model.parameters(),lr=0.00015)
    rng = random.Random(SEED)
    torch.manual_seed(SEED)
    losses = []
    for step in range(1,STEPS+1):
        x,y,valid = batch(rng.sample(rows,4))
        logits,_ = model(x)
        ce = F.cross_entropy(logits.reshape(-1,258),y.reshape(-1),ignore_index=-100)
        kl = logits.new_zeros(())
        if weight:
            with torch.no_grad():
                old,_ = parent(x)
            kl = F.kl_div(F.log_softmax(logits[valid],dim=-1),
                         F.softmax(old[valid],dim=-1),reduction="batchmean")
        loss = ce + weight*kl
        actual = maat_guarded_step(model,opt,logits,loss,step)
        if step in (1,16,32,48,64,80,96):
            losses.append({"step":step,"loss":actual,"ce":float(ce.detach()),"kl":float(kl.detach())})
    return model.eval(),losses


@torch.no_grad()
def assess(model, rows, questions, anchor):
    model.eval()
    outcomes = []
    for r in rows:
        x,y,_ = batch([r])
        logits,_ = model(x)
        nll = F.cross_entropy(logits.reshape(-1,258),y.reshape(-1),ignore_index=-100)
        torch.manual_seed(SEED+r["q"])
        trace = generate_utf8(model,r["prefix"],max_new_tokens=64,temperature=0.75,top_k=40)
        outcomes.append({"q":r["q"],"topic":r["topic"],"target":r["target"],
            "answer_nll":float(nll),"exact":trace["raw_text"]==r["target"],"trace":trace})
    natural = []
    for issue,question in questions:
        ids = ByteTokenizer.encode("Q:"+question+"\nJANUS:",bos=True)
        assert len(ids)+1<=model.config.context_length
        torch.manual_seed(20260901)
        natural.append({"issue":issue,"prompt_sha256":sha(question.encode()),
                        "trace":generate_utf8(model,ids,max_new_tokens=64,temperature=0.75,top_k=40)})
    return {"nll":sum(r["answer_nll"] for r in outcomes)/len(outcomes),
        "exact":sum(r["exact"] for r in outcomes),"total":len(outcomes),"rows":outcomes,
        "real_owner_questions":natural,
        "anchor_loss":eval_loss(model,anchor,EVAL_BATCHES,EVAL_BATCH_SIZE,1366)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--brain",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--issue53",type=Path,required=True)
    p.add_argument("--issue54",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    torch.set_num_threads(2)
    cp=args.brain/"janus_model/checkpoints/promoted.pt"
    assert sha(cp.read_bytes())==PARENT
    parent,_=load_checkpoint(cp,expected_sha256=PARENT)
    parent.eval()
    initial=tensor_hash(parent)
    train_rows,test_rows=read_rows(args.source)
    questions=[]
    for n,path in [(53,args.issue53),(54,args.issue54)]:
        issue=json.loads(path.read_bytes())
        assert issue["number"]==n and issue["user"]["id"]==242020399 and issue["title"]=="[JANUS NATIVE CHAT]"
        questions.append((n,issue["body"]))
    anchor=tokens(DEFAULT_ANCHOR)
    report={"schema":"janus.voice.r22.semantic_expression.v1","run":os.environ["GITHUB_RUN_ID"],
        "voice_revision":os.environ["GITHUB_SHA"],"parent_sha256":PARENT,
        "parent_tensor_sha256":initial,"source_blob":BLOB,"seed":SEED,"steps_per_arm":STEPS,
        "train_q":[r["q"] for r in train_rows],"test_q":[r["q"] for r in test_rows],
        "scope":"archived first selection continuation; not free language or blind semantic exam",
        "baseline":assess(parent,test_rows,questions,anchor),"arms":{},
        "production_promotion":False,"semantic_admission":False,"gs_delta":0,
        "native_maat_numeric_guard":True,"native_nimb_custody":False,"independent_ego":False}
    args.out.mkdir(parents=True,exist_ok=True)
    for name,weight in [("naive",0.),("protected",1.)]:
        candidate,losses=train(parent,train_rows,weight)
        result=assess(candidate,test_rows,questions,anchor)
        result["loss_samples"]=losses
        result["kl_weight"]=weight
        result["tensor_sha256"]=tensor_hash(candidate)
        assert result["tensor_sha256"]!=initial
        result["diagnostic_gate"]=promotion_gate(candidate_loss=result["nll"],
            incumbent_loss=report["baseline"]["nll"],candidate_anchor_loss=result["anchor_loss"],
            incumbent_anchor_loss=report["baseline"]["anchor_loss"])
        path=args.out/(name+".pt")
        save_checkpoint(path,candidate,{"scope":"VOICE R2.2 RESEARCH ONLY","parent_sha256":PARENT})
        result["checkpoint_sha256"]=sha(path.read_bytes())
        restored,_=load_checkpoint(path,expected_sha256=result["checkpoint_sha256"])
        assert tensor_hash(restored)==result["tensor_sha256"]
        result["reload_exact"]=True
        report["arms"][name]=result
    assert tensor_hash(parent)==initial and sha(cp.read_bytes())==PARENT
    report["parent_unchanged"]=True
    report["receipt_sha256"]=sha(canonical(report))
    (args.out/"semantic-receipt.json").write_bytes(canonical(report))
    print("R22_SEMANTIC_EVIDENCE="+canonical(report).decode())


if __name__=="__main__":
    main()
