"""Original HRAiN + GRAF R1.3A read-only memory route, prior to feature audit.
Source identity and cross-route agreement do not imply feature utility.
"""
import argparse, hashlib, importlib.util, json, subprocess, sys, time
from pathlib import Path
from inferential_intelligence_r27 import canon,seal,save,head,verify
from predictive_curiosity_repair import conductor_binding

PINS={"registry":"537a54c719e73686f7f71eace9d666f8e7faaa0a","projection":"f7a53a73ca5fe45cd0c9120ed802bec94c25e4c8","hrain":"d310c3dba0385d9395c42e7b288aeee37fa2fd5d","bridge":"217b14b3448b739fbe494ff909c655781343a258","central":"73f187ca77aa1b24ad71f9b6316bd0b1ce846ede"}
QUERIES=("VOICE","RIVER","TACHYON","FUNDAMENTUM","PR review","forecast calibration","temporal leakage")
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def main():
    p=argparse.ArgumentParser()
    for k in (*PINS,"parent","out","choice"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    for k,pin in PINS.items():assert head(getattr(a,k))==pin,k
    a.out.mkdir(parents=True,exist_ok=True)
    binding=conductor_binding(a.parent)
    plan=json.loads(a.choice.read_bytes());verify(plan)
    assert plan["schema"]=="janus.voice.epistemic_choice.v1" and plan["conductor"]==binding
    from epistemic_choice import CASES,choice
    allowed={q for _,_,opts in CASES for _,q,_ in opts}
    selected=plan["selected_queries"];assert len(selected)<=3 and set(selected)<=allowed
    assert selected==list(dict.fromkeys(r["query"] for r in plan["rows"] if r["query"] is not None))
    sys.path.insert(0,str(a.hrain.resolve()/"tools"))
    import hrain_conversation_context as hr
    projection_path=a.projection/"assets/hrain-registry-index.json"
    raw=projection_path.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()=="b2313b1bdf7a114f9e0ff11de8f4958810f5b8c2"
    projection,ph=hr.load_projection(projection_file=projection_path)
    assert projection["sourceCommit"]==PINS["registry"]
    engine=load("graf_original_index",a.registry/"experiments/unified-memory-v2/janus_unified_memory.py")
    bridge=load("graf_original_bridge",a.bridge/"tools/unified_memory_v2_bridge.py")
    consumer=load("graf_original_consumer",a.central/"tools/demiurge_unified_memory_v2_consumer.py")
    db=a.out.parent/"graf-feature-index.sqlite"
    start=time.monotonic_ns()
    engine.build(a.registry,db);verification=engine.verify(a.registry,db)
    assert verification["source_commit"]==PINS["registry"] and verification["sha256_integrity"]=="PASS"
    save(a.out/"index-verification.json",verification)
    rows=[]
    for q in dict.fromkeys((*QUERIES,*selected)):
        start_query=time.monotonic_ns()
        context=hr.build_context(projection,projection_sha256=ph,query=q,limit=3,hydrate=False)
        assert hr.verify_context(context)
        packet=bridge.make_packet(db,q,expected_commit=PINS["registry"],expected_manifest=verification["source_manifest_sha256"],limit=8)
        graph=consumer.project(packet,source_commit=PINS["registry"],manifest_sha256=verification["source_manifest_sha256"])
        paths={x["path"] for x in context["selected_memories"]}
        matches={x["path"]:x for x in packet["matches"]}
        verified=[]
        for rel in sorted(paths&matches.keys()):
            src=(a.registry/rel).resolve()
            assert src.is_relative_to(a.registry.resolve()) and src.is_file()
            if src.stat().st_size>262144:continue
            raw=src.read_bytes()
            assert sha(raw)==matches[rel]["sha256"]
            verified.append({"path":rel,"sha256":sha(raw),"bytes":len(raw),"claim_verified":False})
        save(a.out/(q+"-hrain.json"),context)
        save(a.out/(q+"-graf.json"),packet)
        save(a.out/(q+"-consumer.json"),graph)
        acquired=[]
        if q in selected:
            for rel,hit in list(matches.items())[:3]:
                src=(a.registry/rel).resolve()
                assert src.is_relative_to(a.registry.resolve()) and src.is_file()
                if src.stat().st_size>262144:continue
                raw=src.read_bytes();assert sha(raw)==hit["sha256"]
                acquired.append({"path":rel,"sha256":sha(raw),"bytes":len(raw),"claim_verified":False})
        row={"query":q,"neural_selected":q in selected,"selected_source_bytes_verified":acquired,"hrain_count":len(paths),"graf_count":len(matches),"overlap_source_verified":verified,"hrain_hash":context["context_hash"],"graf_hash":packet["packet_sha256"],"consumer_hash":graph["receipt_sha256"],"wall_ns":time.monotonic_ns()-start_query}
        rows.append(row);print("FEATURE_MEMORY_ROW="+canon(row).decode(),flush=True)
    result=seal({"schema":"janus.voice.feature_memory_route.v1","conductor":binding,"pins":PINS,"index_docs":verification["indexed_json"],"index_manifest":verification["source_manifest_sha256"],"index_bytes":db.stat().st_size,"queries":rows,"choice_sha256":plan["sha256"],"neural_selected_queries":selected,"wall_ns":time.monotonic_ns()-start,"scope":"original GRAF R1.3A index/bridge/consumer and original HRAiN on same pinned public memory; read-only context, not proof of feature relevance or BEETLE delivery","training":False,"gs_delta":0})
    save(a.out/"memory-receipt.json",result)
    print("FEATURE_MEMORY_RESULT="+canon(result).decode(),flush=True)
if __name__=="__main__":main()
