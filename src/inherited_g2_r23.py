"""R2.3: restore original ESSENCE G2, compare inherited adapter to base.
Archived real owner questions, not a blind independent exam. No training.
"""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

import torch
from peft import PeftModel
from tools import essence_v46_oracle_descendant as base
from tools import essence_v48_recurrent_state as lineage

CODE="f40ae61237e1f97d73bd664dee13547f3361e2e6"
STATE="890a69e7b9abd8fd0886515490b4f237ada05dcf"
QUESTIONS=(39,40,44)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def read_question(path, number):
    raw=path.read_bytes()
    issue=json.loads(raw)
    assert issue["number"]==number and issue["user"]["id"]==242020399
    assert issue["title"].startswith("[JANUS CHAT]")
    block=issue["body"].partition("### Message")[2].partition("### Conversation mode")[0].strip()
    command,sep,question=block.partition(" ")
    assert command in ("/qwen","/council") and sep and question and len(question)<=2000
    return {"issue":number,"issue_id":issue["id"],"source_sha256":sha(raw),
            "body_sha256":sha(issue["body"].encode()),"question":question,
            "question_sha256":sha(question.encode())}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--brain",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--questions",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    for root,pin in [(a.brain,CODE),(a.model,STATE)]:
        assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==pin
    md=a.model/"models/gen0002"
    lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    questions=[read_question(a.questions/f"{n}.json",n) for n in QUESTIONS]
    tk,parent=base.tokenizer_and_base({})
    model=PeftModel.from_pretrained(parent,str(md),is_trainable=False).to("cpu").eval()
    model.config.use_cache=True
    torch.set_num_threads(4)
    a.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for q in questions:
        ids=tk.apply_chat_template([{"role":"user","content":q["question"]}],
                   tokenize=True,add_generation_prompt=True,return_tensors="pt")
        assert ids.shape[1]<=1024
        for arm in ("base_only","inherited_G2"):
            def generate():
                with torch.inference_mode():
                    return model.generate(ids,attention_mask=torch.ones_like(ids),
                        max_new_tokens=128,do_sample=False,pad_token_id=tk.eos_token_id,use_cache=True)
            if arm=="base_only":
                with model.disable_adapter():
                    out=generate()
            else:
                out=generate()
            assert torch.equal(ids,out[:,:ids.shape[1]])
            output=out[0,ids.shape[1]:].tolist()
            text=tk.decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)
            eos=model.generation_config.eos_token_id
            eos=[eos] if isinstance(eos,int) else eos or []
            row={"arm":arm,"question_sha256":q["question_sha256"],"issue":q["issue"],
                 "input_ids":ids[0].tolist(),"output_ids":output,"raw_text":text,
                 "raw_text_sha256":sha(text.encode()),"stop":"EOS" if output and output[-1] in eos else "LIMIT",
                 "independent_semantic_verdict":"HOLD","native_v1":False}
            row["row_sha256"]=sha(canonical(row))
            rows.append(row)
            print("R23_RAW="+canonical(row).decode(),flush=True)
    lineage.check_model(md,lineage.GEN2_SHA,lineage.GEN2_LINEAGE)
    receipt={"schema":"janus.voice.r23.inherited_g2_replay.v1","run_id":os.environ["GITHUB_RUN_ID"],
        "source_revision":os.environ["GITHUB_SHA"],"brain_code":CODE,"model_state":STATE,
        "base_model":base.MODEL,"base_revision":base.REVISION,"adapter_sha256":lineage.GEN2_SHA,
        "lineage_sha256":lineage.GEN2_LINEAGE,"questions":questions,"rows":rows,
        "model_weights_changed":False,"training":False,"paid_inference_calls":0,
        "new_to_r22":True,"unknown_prior_g2_exposure":True,"independent_ego":False,
        "production_admission":False,"gs_delta":0}
    receipt["receipt_sha256"]=sha(canonical(receipt))
    (a.out/"g2-replay.json").write_bytes(canonical(receipt))
    print("R23_RECEIPT="+canonical(receipt).decode(),flush=True)

if __name__=="__main__":
    main()
