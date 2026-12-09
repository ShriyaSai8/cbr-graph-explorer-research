#!/usr/bin/env python3
"""Autonomous cardiometabolic evidence -> seeds -> recursive CBR discovery dry run."""

from __future__ import annotations

import argparse, csv, json, os, re, ssl, time, urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import pandas as pd


def norm(x: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", x.casefold()).strip()


def post_json(url: str, payload: dict, token: str | None = None, timeout: int = 180) -> dict:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as response:
        return json.load(response)


def llm_json(base: str, token: str, model: str, messages: list[dict], schema: dict) -> tuple[dict, dict]:
    payload = {
        "model": model, "messages": messages, "stream": False, "think": False, "format": schema,
        "options": {"temperature": 0, "num_ctx": 32768, "num_predict": 5000},
    }
    started = time.monotonic()
    raw = post_json(base.rstrip("/") + "/ollama/api/chat", payload, token)
    content = raw["message"]["content"]
    return json.loads(content), {"elapsed_seconds": round(time.monotonic()-started, 3), "raw_response": raw}


ANSWER_SCHEMA = {"type":"object","properties":{"answers":{"type":"array","items":{"type":"object","properties":{
    "question_id":{"type":"string"},"label":{"type":"string"},"semantic_role":{"type":"string"},
    "relationship_to_domain":{"type":"string"},"source_id":{"type":"string"},"supporting_quote":{"type":"string"},
    "rationale":{"type":"string"}},"required":["question_id","label","semantic_role","relationship_to_domain","source_id","supporting_quote","rationale"],"additionalProperties":False}}},"required":["answers"],"additionalProperties":False}

SEED_SCHEMA = {"type":"object","properties":{"decisions":{"type":"array","items":{"type":"object","properties":{
    "answer_label":{"type":"string"},"selected_concept_id":{"type":"string"},"selected_concept_name":{"type":"string"},
    "semantic_fit":{"type":"string","enum":["good","partial","poor"]},"confidence":{"type":"number"},
    "rationale":{"type":"string"},"rejected_concept_ids":{"type":"array","items":{"type":"string"}}},
    "required":["answer_label","selected_concept_id","selected_concept_name","semantic_fit","confidence","rationale","rejected_concept_ids"],"additionalProperties":False}}},"required":["decisions"],"additionalProperties":False}


def extract_answers(domain: dict, sources: list, llm: tuple[str,str,str]) -> tuple[dict,dict]:
    base, token, model = llm
    prompt = {"domain":domain,"sources":sources,"instructions":[
        "Answer only the supplied competency questions.", "Every answer must be explicitly supported by one source passage.",
        "Copy a short supporting quote from that passage; do not use outside knowledge.",
        "Keep distinct measurements, behaviours, exposures and clinical states separate."
    ]}
    return llm_json(base, token, model, [{"role":"system","content":"Extract auditable biomedical domain answers as JSON. Do not invent evidence."},{"role":"user","content":json.dumps(prompt)}], ANSWER_SCHEMA)


def candidate_search(concept: Path, synonym: Path, answers: list[dict], limit: int = 12) -> dict[str,list[dict]]:
    labels={a["label"] for a in answers}; label_norm={x:norm(x) for x in labels}; hits=defaultdict(dict)
    columns=["concept_id","concept_name","domain_id","vocabulary_id","concept_class_id","standard_concept","concept_code","invalid_reason"]
    concept_rows={}
    for chunk in pd.read_csv(concept,sep="\t",dtype=str,keep_default_na=False,chunksize=250000):
        chunk=chunk[(chunk.vocabulary_id=="SNOMED") & (chunk.invalid_reason=="")]
        for r in chunk[columns].to_dict("records"):
            concept_rows[r["concept_id"]]=r; n=norm(r["concept_name"])
            for label,ln in label_norm.items():
                score=SequenceMatcher(None,ln,n).ratio()
                if n==ln or score>=0.72: hits[label][r["concept_id"]]={**r,"match_text":r["concept_name"],"match_type":"name","lexical_score":round(score,4)}
    for chunk in pd.read_csv(synonym,sep="\t",dtype=str,keep_default_na=False,chunksize=250000):
        for r in chunk.to_dict("records"):
            c=concept_rows.get(r["concept_id"])
            if not c: continue
            n=norm(r["concept_synonym_name"])
            for label,ln in label_norm.items():
                score=SequenceMatcher(None,ln,n).ratio()
                if n==ln or score>=0.78:
                    old=hits[label].get(r["concept_id"])
                    if not old or score>old["lexical_score"]: hits[label][r["concept_id"]]={**c,"match_text":r["concept_synonym_name"],"match_type":"synonym","lexical_score":round(score,4)}
    return {label:sorted(rows.values(),key=lambda r:(r["standard_concept"]=="S",r["lexical_score"]),reverse=True)[:limit] for label,rows in hits.items()}


def choose_seeds(answers: list[dict], candidates: dict, llm: tuple[str,str,str]) -> tuple[dict,dict]:
    base,token,model=llm
    data=[{"answer":a,"candidates":candidates.get(a["label"],[])} for a in answers]
    instructions=["Select only from supplied candidate concept IDs.","Prefer semantic meaning and concept class over lexical similarity.","Return an empty selected_concept_id if no candidate is defensible.","A measurement, behaviour, disorder, substance and qualifier are not interchangeable."]
    return llm_json(base,token,model,[{"role":"system","content":"Rank SNOMED grounding candidates. Never invent a concept ID."},{"role":"user","content":json.dumps({"items":data,"instructions":instructions})}],SEED_SCHEMA)


def validate_decisions(decisions: list[dict], candidates: dict) -> list[dict]:
    out=[]
    for d in decisions:
        allowed={x["concept_id"]:x for x in candidates.get(d["answer_label"],[])}; cid=d["selected_concept_id"]
        valid=bool(cid) and cid in allowed and d["selected_concept_name"]==allowed[cid]["concept_name"]
        out.append({**d,"deterministic_valid":valid,"validation_error":"" if valid else "selection_not_present_or_name_mismatch"})
    return out


def load_cbr(path: Path) -> pd.DataFrame:
    return pd.read_excel(path,sheet_name="Semantic Edges",dtype=str).fillna("")


def hierarchy(seed_ids: set[str], mapped_ids: set[str], ancestor: Path, max_hops: int) -> pd.DataFrame:
    parts=[]
    for ch in pd.read_csv(ancestor,sep="\t",dtype=str,keep_default_na=False,chunksize=1000000):
        dist=pd.to_numeric(ch.min_levels_of_separation,errors="coerce")
        q=ch[ch.ancestor_concept_id.isin(seed_ids)&ch.descendant_concept_id.isin(mapped_ids)&(dist<=max_hops)].copy()
        if len(q): parts.append(q)
    return pd.concat(parts,ignore_index=True) if parts else pd.DataFrame(columns=["ancestor_concept_id","descendant_concept_id","min_levels_of_separation","max_levels_of_separation"])


def related_edges(root_ids: set[str], mapped_ids: set[str], relationships: Path) -> pd.DataFrame:
    parts=[]
    excluded={"Maps to","Mapped from","Is a","Subsumes","Concept replaces","Concept replaced by"}
    for ch in pd.read_csv(relationships,sep="\t",dtype=str,keep_default_na=False,chunksize=1000000):
        q=ch[((ch.concept_id_1.isin(root_ids)&ch.concept_id_2.isin(mapped_ids))|(ch.concept_id_2.isin(root_ids)&ch.concept_id_1.isin(mapped_ids))) & (ch.invalid_reason=="") & ~ch.relationship_id.isin(excluded)].copy()
        if len(q): parts.append(q)
    return pd.concat(parts,ignore_index=True) if parts else pd.DataFrame(columns=["concept_id_1","concept_id_2","relationship_id"])


def trapi(seed_rows: list[dict], endpoint: str, limit: int = 6) -> list[dict]:
    reports=[]
    for d in seed_rows[:limit]:
        if not d["deterministic_valid"]: continue
        curie="SNOMEDCT:"+next((c["concept_code"] for c in d["candidate_rows"] if c["concept_id"]==d["selected_concept_id"]),"")
        if curie.endswith(":"): continue
        payload={"message":{"query_graph":{"nodes":{"root":{"ids":[curie]},"candidate":{}},"edges":{"e":{"subject":"root","object":"candidate","predicates":["biolink:related_to"]}}}},"workflow":[{"id":"lookup"}]}
        try:
            response=post_json(endpoint,payload,timeout=180); status="success"
        except Exception as exc:
            response={}; status=f"{type(exc).__name__}: {exc}"
        msg=response.get("message") or {}; kg=msg.get("knowledge_graph") or {}
        reports.append({"answer_label":d["answer_label"],"root_curie":curie,"status":status,"request":payload,"result_count":len(msg.get("results") or []),"nodes":kg.get("nodes") or {},"edges":kg.get("edges") or {}})
    return reports


def main() -> None:
    p=argparse.ArgumentParser(); p.add_argument("--concept",type=Path,required=True); p.add_argument("--synonym",type=Path,required=True); p.add_argument("--ancestor",type=Path,required=True); p.add_argument("--relationships",type=Path,required=True); p.add_argument("--cbr",type=Path,required=True); p.add_argument("--output",type=Path,default=Path("output/run")); p.add_argument("--model",default="qwen3.8:27b"); p.add_argument("--gateway",default="https://ollama-playground.cbr-iisc.ac.in"); p.add_argument("--trapi",default="https://robokop-automat.apps.renci.org/robokopkg/query"); p.add_argument("--max-hops",type=int,default=2); args=p.parse_args()
    token=os.environ.get("CBR_LLM_API_KEY");
    if not token: raise SystemExit("CBR_LLM_API_KEY is not set; export it in the backend shell. Do not put it in files or CLI arguments.")
    base=Path(__file__).parent; domain=json.loads((base/'input/domain.json').read_text()); sources=json.loads((base/'input/source_passages.json').read_text()); args.output.mkdir(parents=True,exist_ok=True)
    manifest={"started_at":datetime.now(timezone.utc).isoformat(),"model":args.model,"gateway":args.gateway,"domain":domain["domain_id"]}; (args.output/'run_manifest.json').write_text(json.dumps(manifest,indent=2))
    answers,answer_raw=extract_answers(domain,sources,(args.gateway,token,args.model)); (args.output/'01_evidence_answers.json').write_text(json.dumps(answers,indent=2)); (args.output/'raw_01_llm.json').write_text(json.dumps(answer_raw,indent=2))
    candidates=candidate_search(args.concept,args.synonym,answers["answers"]); (args.output/'02_grounding_candidates.json').write_text(json.dumps(candidates,indent=2))
    seeds,seed_raw=choose_seeds(answers["answers"],candidates,(args.gateway,token,args.model)); valid=validate_decisions(seeds["decisions"],candidates)
    for d in valid: d["candidate_rows"]=candidates.get(d["answer_label"],[])
    (args.output/'03_seed_decisions.json').write_text(json.dumps(valid,indent=2)); (args.output/'raw_02_llm.json').write_text(json.dumps(seed_raw,indent=2))
    cbr=load_cbr(args.cbr); mapped=set(cbr.mapped_concept_id); seed_ids={d["selected_concept_id"] for d in valid if d["deterministic_valid"]}
    h=hierarchy(seed_ids,mapped,args.ancestor,args.max_hops); h.merge(cbr,left_on='descendant_concept_id',right_on='mapped_concept_id').to_csv(args.output/'04_hierarchy_cbr_paths.csv',index=False)
    r1=related_edges(seed_ids,mapped,args.relationships); r1.to_csv(args.output/'05_nontaxonomic_cbr_edges.csv',index=False)
    # Repeat the same expansion once from newly reached CBR concepts.
    frontier=set(h.descendant_concept_id)|set(r1.concept_id_1).intersection(mapped)|set(r1.concept_id_2).intersection(mapped)
    r2=related_edges(frontier,mapped,args.relationships); r2.to_csv(args.output/'06_recursive_cbr_edges.csv',index=False)
    t=trapi(valid,args.trapi); (args.output/'07_trapi_raw.json').write_text(json.dumps(t,indent=2))
    summary={"answers":len(answers['answers']),"valid_seeds":sum(d['deterministic_valid'] for d in valid),"hierarchy_paths":len(h),"hierarchy_cbr_variables":int(h.merge(cbr,left_on='descendant_concept_id',right_on='mapped_concept_id').source_local_concept_id.nunique()) if len(h) else 0,"nontaxonomic_edges":len(r1),"recursive_edges":len(r2),"trapi_queries":len(t),"trapi_successes":sum(x['status']=='success' for x in t)}
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))

if __name__=="__main__": main()
