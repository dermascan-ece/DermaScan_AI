"""Local human review and explicitly provisional conservative split constraints."""

import base64
import io
import json
from pathlib import Path
from typing import Any

import polars as pl
from PIL import Image, ImageOps

from dermascan.io import fingerprint, safe_path, sha256, write_json


def conservative_constraints(
    frame: pl.DataFrame,
    pairs: list[dict[str, Any]],
    *,
    methods: tuple[str, ...] = ("perceptual_hash",),
) -> pl.DataFrame:
    """Co-locate every pHash candidate without asserting a duplicate or diagnosis.

    This is a candidate scenario only. Human protocol approval is still required.
    dHash-only similarities are not silently considered resolved.
    """
    ids = frame["image_id"].to_list()
    parent = {identifier: identifier for identifier in ids}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    for pair in pairs:
        if not set(methods).intersection(pair.get("distances", {})):
            continue
        if pair["left"] not in parent or pair["right"] not in parent:
            continue
        parent[find(pair["right"])] = find(pair["left"])
    components: dict[str, list[str]] = {}
    for identifier in ids:
        components.setdefault(find(identifier), []).append(identifier)
    groups = {
        identifier: (
            "provisional-phash:" if methods == ("perceptual_hash",) else "provisional-allhash:"
        )
        + min(group)
        for group in components.values()
        if len(group) > 1
        for identifier in group
    }
    return frame.with_columns(
        pl.Series(
            "split_constraint_group",
            [groups.get(identifier) for identifier in ids],
            dtype=pl.String,
        )
    )


def review_html(
    catalogue: Path, candidate_pairs: Path, split: Path, root: Path, output: Path, limit: int = 250
) -> dict[str, Any]:
    from dermascan.split import verify_split

    verify_split(split)
    rows = {r["image_id"]: r for r in pl.read_parquet(catalogue).to_dicts()}
    assignments = {}
    for part in ["train", "validation", "test", "external"]:
        assignments.update(
            dict.fromkeys(pl.read_parquet(split / f"{part}.parquet")["image_id"], part)
        )
    pairs = json.loads(candidate_pairs.read_text(encoding="utf-8"))
    selected = [
        p
        for p in pairs
        if p["status"] == "review_required"
        and p["left"] in assignments
        and p["right"] in assignments
        and assignments[p["left"]] != assignments[p["right"]]
        and "perceptual_hash" in p.get("distances", {})
    ]
    selected.sort(
        key=lambda p: (
            p.get("priority") != "both_hashes",
            sum(p["distances"].values()),
            p["left"],
            p["right"],
        )
    )
    entries = []
    for pair in selected[:limit]:
        entry = {
            **pair,
            "validation_status": "unreviewed",
            "proposed_decision": "uncertain",
            "images": [],
        }
        for side in ["left", "right"]:
            row = rows[pair[side]]
            if row.get("usage_status") != "reviewed" or not row.get("license"):
                raise ValueError("Review thumbnails require reviewed image rights")
            with Image.open(safe_path(root, row["image_path"])) as image:
                thumb = ImageOps.exif_transpose(image).convert("RGB")
                thumb.thumbnail((320, 240))
                buffer = io.BytesIO()
                thumb.save(buffer, format="JPEG", quality=82)
            entry["images"].append(
                {
                    "image_id": row["image_id"],
                    "dataset": row["dataset"],
                    "partition": assignments[row["image_id"]],
                    "patient_id": row.get("patient_id"),
                    "lesion_id": row.get("lesion_id"),
                    "source_label": row["original_label"],
                    "thumbnail": "data:image/jpeg;base64,"
                    + base64.b64encode(buffer.getvalue()).decode(),
                }
            )
        entries.append(entry)
    summary = {
        "catalogue_sha256": sha256(catalogue),
        "split_manifest_sha256": sha256(split / "split_manifest.json"),
        "candidate_pairs_sha256": sha256(candidate_pairs),
        "eligible_critical_cross_pairs": len(selected),
        "displayed_pairs": len(entries),
        "truncated": len(selected) > limit,
        "decisions_automatically_approved": 0,
        "contains_medical_thumbnails": True,
        "do_not_include_in_code_or_evidence_zip": True,
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "review_manifest.json", summary)
    data = json.dumps(entries, ensure_ascii=False).replace("<", "\\u003c")
    key = fingerprint(summary)
    document = """<!doctype html><html lang="fr"><meta charset="utf-8"><title>Revue P2 des similarités</title>
<style>body{font:16px system-ui;background:#f4f7fb;color:#14243a;margin:24px;max-width:1200px}article{background:white;border:1px solid #ccd7e4;padding:18px;border-radius:12px;margin:18px 0}.images{display:flex;gap:24px;flex-wrap:wrap}figure{margin:0;max-width:46%}img{max-width:100%;height:auto}button,select,input{font:inherit;padding:8px;margin:6px}label{display:inline-block}small{display:block}</style>
<h1>Revue des similarités inter-partitions</h1><p>Photographies locales sous licence : ne pas publier ce rapport. Aucune paire n’est confirmée automatiquement. pHash/dHash sont des signaux techniques.</p>
<label>P2-A <input id="first" aria-label="Premier relecteur"></label><label>P2-B <input id="second" aria-label="Second relecteur"></label>
<button id="export">Exporter les propositions JSON</button><p id="status" role="status"></p><main id="pairs"></main>
<script>const rows=DATA;const key='KEY';let saved=JSON.parse(localStorage.getItem(key)||'{}');
const options=['uncertain','confirmed_duplicate','same_lesion','independent','provisional_exclusion'];
for(const [i,row] of rows.entries()){let article=document.createElement('article');let h=document.createElement('h2');h.textContent=`Paire ${i+1} · ${row.priority} · ${JSON.stringify(row.distances)}`;article.append(h);let pics=document.createElement('div');pics.className='images';for(const info of row.images){let fig=document.createElement('figure'),img=document.createElement('img'),cap=document.createElement('figcaption');img.src=info.thumbnail;img.alt=info.image_id;cap.textContent=JSON.stringify({...info,thumbnail:undefined});fig.append(img,cap);pics.append(fig)}article.append(pics);let select=document.createElement('select');select.setAttribute('aria-label',`Décision paire ${i+1}`);for(const value of options){let opt=document.createElement('option');opt.value=value;opt.textContent=value;select.append(opt)}select.value=saved[i]?.decision||'uncertain';let reason=document.createElement('input');reason.placeholder='Justification de la proposition';reason.setAttribute('aria-label',`Justification paire ${i+1}`);reason.value=saved[i]?.reason||'';const save=()=>{saved[i]={decision:select.value,reason:reason.value};localStorage.setItem(key,JSON.stringify(saved))};select.onchange=save;reason.oninput=save;article.append(select,reason);document.getElementById('pairs').append(article)}
document.getElementById('export').onclick=()=>{let first=document.getElementById('first').value.trim(),second=document.getElementById('second').value.trim();if(!first||!second||first===second){document.getElementById('status').textContent='Deux noms distincts sont requis. Cet export reste une proposition, sans gel du test.';return}const result={source_fingerprint:key,reviewers:[first,second],date:new Date().toISOString(),status:'human_proposals_not_split_approval',pairs:rows.map((r,i)=>({left:r.left,right:r.right,...(saved[i]||{decision:'uncertain',reason:''})}))};let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));a.download='p2_pair_review_proposals.json';a.click();URL.revokeObjectURL(a.href)};
</script></html>""".replace("KEY", key).replace("DATA", data)
    (output / "review.html").write_text(document, encoding="utf-8")
    return summary
