#!/usr/bin/env python3
"""Compare equivalent geographic CDSE STAC Item Search requests over GET and POST."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import requests
from shapely.geometry import shape
from scripts.probe_cdse_stac_search import API_BASE, _json_or_none, _request
from scripts.probe_sentinel_item_search_retries import build_target_queries
from scripts.probe_sentinel_transport_contract import COLLECTION, _PacedSession, _catalogue_preflight, _request_shape, _response_summary, transport_error_summary
from scripts.probe_sentinel_item_search_transport import build_get_params

def _coordinate_count(geometry: dict[str, Any]) -> int:
    def count(value: Any) -> int:
        if isinstance(value, (list, tuple)):
            if len(value) >= 2 and all(isinstance(part, (int, float)) for part in value[:2]): return 1
            return sum(count(part) for part in value)
        return 0
    return count(geometry.get("coordinates"))

def _utc_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None: parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)

def _time_interval(value: str) -> str:
    moment = _utc_datetime(value)
    start = (moment-timedelta(seconds=1)).isoformat(timespec="microseconds").replace("+00:00","Z")
    end = (moment+timedelta(seconds=1)).isoformat(timespec="microseconds").replace("+00:00","Z")
    return f"{start}/{end}"

def _request_summary(session, method: str, url: str, query: dict[str, Any], expected_item_id: str | None=None) -> dict[str, Any]:
    profile = _request_shape(method,url,query)
    try:
        if method=="GET": response=_request(session,"GET",url,params=build_get_params(query))
        else: response=_request(session,"POST",url,body=query)
    except requests.RequestException as exc:
        return {"outcome":"transport_error","transport_error":transport_error_summary(exc),"request_shape":profile,"feature_count":None,"expected_item_returned":False if expected_item_id else None}
    summary={"request_shape":profile,**_response_summary(response)}
    parsed=_json_or_none(response) if response.status_code==200 and not response.is_redirect else None
    features=parsed.get("features") if isinstance(parsed,dict) else None
    if isinstance(features,list):
        summary["feature_count"]=len(features)
        if expected_item_id is not None:
            summary["expected_item_returned"]=any(isinstance(f,dict) and f.get("id")==expected_item_id for f in features)
    elif expected_item_id is not None: summary["expected_item_returned"]=False
    return summary

def _lookup_known_item(session,url,item_id):
    params={"collections":COLLECTION,"ids":item_id,"limit":"1"}
    prepared=requests.Request("GET",url,params=params).prepare()
    profile={"json_body_bytes":0,"encoded_url_bytes":len(prepared.url.encode("utf-8")),"query_parameter_names":["collections","ids","limit"]}
    try: response=_request(session,"GET",url,params=params)
    except requests.RequestException as exc:
        return {"method":"GET","stage":"known_item_id_lookup","request_shape":profile,"outcome":"transport_error","transport_error":transport_error_summary(exc),"expected_item_returned":False},None
    summary={"method":"GET","stage":"known_item_id_lookup","request_shape":profile,**_response_summary(response)}
    payload=_json_or_none(response) if response.status_code==200 and not response.is_redirect else None
    features=payload.get("features") if isinstance(payload,dict) else None
    matched=next((f for f in features if isinstance(f,dict) and f.get("id")==item_id),None) if isinstance(features,list) else None
    summary["expected_item_returned"]=matched is not None
    if matched is None: return summary,None
    geometry=matched.get("geometry")
    props=matched.get("properties") if isinstance(matched.get("properties"),dict) else {}
    acquired=props.get("datetime")
    if not isinstance(geometry,dict) or not isinstance(acquired,str):
        summary["expected_item_geometry_available"]=False
        return summary,None
    try:
        geom=shape(geometry)
        if geom.is_empty or not geom.is_valid or geom.geom_type not in {"Polygon","MultiPolygon"}: raise ValueError()
        _utc_datetime(acquired)
    except (TypeError,ValueError):
        summary["expected_item_geometry_available"]=False
        return summary,None
    summary["expected_item_geometry_available"]=True
    return summary,{"geometry":geometry,"acquired_at":acquired,"geometry_type":geom.geom_type,"geometry_coordinate_count":_coordinate_count(geometry)}

def _method_pair(session,endpoints,query,stage,expected_item_id=None):
    rows=[]
    for method in ("GET","POST"):
        url=endpoints.get(method)
        if not url:
            rows.append({"stage":stage,"method":method,"outcome":"not_advertised","feature_count":None,"expected_item_returned":False if expected_item_id else None})
        else:
            rows.append({"stage":stage,"method":method,**_request_summary(session,method,url,query,expected_item_id)})
    return rows

def _pair_comparison(rows):
    by={r["method"]:r for r in rows}; get=by.get("GET",{}); post=by.get("POST",{})
    return {
        "same_query_semantics":True,
        "get_outcome":get.get("outcome"),"post_outcome":post.get("outcome"),
        "get_feature_count":get.get("feature_count"),"post_feature_count":post.get("feature_count"),
        "feature_count_equal":get.get("feature_count")==post.get("feature_count") if get.get("feature_count") is not None and post.get("feature_count") is not None else None,
        "response_sha256_equal":get.get("body_sha256")==post.get("body_sha256") if get.get("body_sha256") and post.get("body_sha256") else None,
    }

def _safety():
    return {"metadata_only":True,"item_search_requests_max":5,"asset_requests":0,"raster_downloads":0,"quicklook_requests":0,"pagination_requests":0,"redirects_followed":0,"request_bodies_persisted":False,"response_bodies_persisted":False,"item_ids_persisted":False,"event_geometries_persisted":False,"asset_links_persisted":False,"archive_modified":False,"azure_writes":0,"customer_publication":False}

def run_geographic_comparison(scene_index_path:Path,target_query:dict[str,Any],session=None,*,api_base:str=API_BASE,pace:bool=True):
    if not isinstance(target_query,dict) or not isinstance(target_query.get("intersects"),dict): raise ValueError("target query must contain an intersects geometry")
    if target_query.get("collections")!=[COLLECTION] or not isinstance(target_query.get("datetime"),str): raise ValueError("target query must use Sentinel-2 L2A collection and datetime")
    target=dict(target_query); target["limit"]=1; target.setdefault("fields",{"exclude":["assets","links"]})
    index=json.loads(scene_index_path.read_text(encoding="utf-8"))
    item_id=next((key for key,meta in index.items() if isinstance(key,str) and key and isinstance(meta,dict) and meta.get("collection")==COLLECTION and isinstance(meta.get("acquired_at"),str)),None)
    if not item_id: raise RuntimeError("no known Sentinel-2 L2A item in scene index")
    client=session or requests.Session()
    if pace: client=_PacedSession(client)
    catalogue=_catalogue_preflight(client,api_base.rstrip("/"))
    links=catalogue.pop("_search_links"); catalogue.pop("_landing",None); catalogue.pop("_landing_url",None)
    endpoints={m:next((row["_url"] for row in links if row["method"]==m),None) for m in ("GET","POST")}
    if not endpoints.get("GET"): raise RuntimeError("catalogue does not advertise GET Search required for known-item lookup")
    lookup,known=_lookup_known_item(client,endpoints["GET"],item_id)
    if known is None:
        return {"schema_version":1,"status":"positive_reference_unavailable","catalogue":catalogue,"diagnostics":[lookup],"safety":_safety()}
    positive={"collections":[COLLECTION],"datetime":_time_interval(known["acquired_at"]),"intersects":known["geometry"],"limit":1,"fields":{"exclude":["assets","links"]}}
    positive_rows=_method_pair(client,endpoints,positive,"known_item_footprint_positive_control",item_id)
    target_rows=_method_pair(client,endpoints,target,"previous_event_geometry_query")
    return {
        "schema_version":1,"status":"complete","catalogue":catalogue,
        "positive_reference":{"collection":COLLECTION,"acquired_at":known["acquired_at"],"geometry_type":known["geometry_type"],"geometry_coordinate_count":known["geometry_coordinate_count"],"known_item_id_lookup_confirmed":True},
        "positive_control_comparison":_pair_comparison(positive_rows),
        "event_geometry_comparison":_pair_comparison(target_rows),
        "diagnostics":[lookup,*positive_rows,*target_rows],"safety":_safety(),
    }

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir",type=Path,default=Path("data"))
    parser.add_argument("--scene-index",type=Path,default=Path("data/scene_index.json"))
    parser.add_argument("--sample-index",type=int,default=6)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        queries=build_target_queries(args.data_dir,(args.sample_index,))
        report=run_geographic_comparison(args.scene_index,queries[0])
        code=0 if report["status"]=="complete" else 2
    except Exception as exc:
        report={"schema_version":1,"status":"failed_closed","error_type":type(exc).__name__,"diagnostics":[],"safety":_safety()}
        code=2
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"diagnostic_count":len(report.get("diagnostics",[])),"safety":report["safety"]},ensure_ascii=False))
    return code

if __name__=="__main__": raise SystemExit(main())
