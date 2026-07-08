from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timezone, timedelta
from typing import List, Optional
import os

from backend.database import get_db, engine
from backend.models import HostDetail, ModDetail, DiskTsar, PrefTsar
from dotenv import load_dotenv

load_dotenv()

BJ = timezone(timedelta(hours=8))

app = FastAPI(title="DataCenter Monitor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.isdir(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(frontend_path, "index.html"))

    @app.get("/{full_path:path}")
    async def serve_frontend(request, full_path: str):
        file_path = os.path.join(frontend_path, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_path, "index.html"))


def bj_now():
    return datetime.now(BJ)


def ts_to_bj(ts):
    return datetime.fromtimestamp(int(ts) / 1000, tz=BJ)


@app.get("/api/health")
def health():
    return {"status": "ok", "time": bj_now().isoformat()}


@app.get("/api/overview")
def overview(db: Session = Depends(get_db)):
    total_hosts = db.query(func.count(HostDetail.hostid)).scalar()
    disk_rows = db.query(func.count(DiskTsar.id)).scalar()
    pref_rows = db.query(func.count(PrefTsar.id)).scalar()
    ts_min = db.query(func.min(DiskTsar.ts)).scalar()
    ts_max = db.query(func.max(DiskTsar.ts)).scalar()

    latest_ts = ts_max or ts_min or 0
    latest_dt = ts_to_bj(latest_ts)

    cpu_avg = db.query(func.avg(PrefTsar.value)).filter(
        PrefTsar.mod == "cpu_usage", PrefTsar.ts == ts_max
    ).scalar()
    mem_avg = db.query(func.avg(PrefTsar.value)).filter(
        PrefTsar.mod == "mem_used", PrefTsar.ts == ts_max
    ).scalar()
    disk_iops = db.query(func.avg(DiskTsar.value)).filter(
        DiskTsar.mod.in_(["sda_rqm","sdb_rqm","sdc_rqm","sdd_rqm","sde_rqm"]),
        DiskTsar.tag == "disk_rqm_per_sec",
        DiskTsar.ts == ts_max
    ).scalar()
    net_in = db.query(func.avg(PrefTsar.value)).filter(
        PrefTsar.mod == "net_in", PrefTsar.ts == ts_max
    ).scalar()

    return {
        "total_hosts": total_hosts,
        "disk_rows": disk_rows,
        "pref_rows": pref_rows,
        "data_range": {
            "start": ts_to_bj(ts_min).isoformat() if ts_min else None,
            "end": latest_dt.isoformat(),
        },
        "latest_ts": latest_ts,
        "latest_dt": latest_dt.isoformat(),
        "cpu_avg": round(float(cpu_avg), 2) if cpu_avg else 0,
        "mem_avg": round(float(mem_avg), 2) if mem_avg else 0,
        "disk_iops": round(float(disk_iops), 2) if disk_iops else 0,
        "net_in": round(float(net_in), 2) if net_in else 0,
    }


@app.get("/api/hosts")
def list_hosts(db: Session = Depends(get_db)):
    hosts = db.query(HostDetail).order_by(HostDetail.hostid).all()
    return [
        {
            "hostid": h.hostid,
            "hostname": h.hostname,
            "owner": h.owner,
            "model": h.model,
            "location1": h.location1,
            "location2": h.location2,
        }
        for h in hosts
    ]


@app.get("/api/hosts/top")
def top_hosts(metric: str = "cpu_usage", limit: int = 10, db: Session = Depends(get_db)):
    ts_max = db.query(func.max(PrefTsar.ts)).scalar()
    if not ts_max:
        return []
    q = db.query(
        PrefTsar.hostid,
        func.avg(PrefTsar.value).label("avg_val")
    ).filter(
        PrefTsar.mod == metric,
        PrefTsar.ts == ts_max
    ).group_by(PrefTsar.hostid).order_by(desc("avg_val")).limit(limit).all()
    return [{"hostid": r.hostid, "value": round(float(r.avg_val), 2)} for r in q]


@app.get("/api/metrics/timeseries")
def timeseries(
    mod: str,
    agg: str = "avg",
    period: str = "hour",
    db: Session = Depends(get_db),
):
    table = PrefTsar if not mod.startswith("sd") else DiskTsar
    q = db.query(
        table.ts,
        func.avg(table.value).label("v"),
    ).filter(table.mod == mod)

    if period == "hour":
        q = q.group_by(table.ts).order_by(table.ts.asc())
    else:
        # minute bucket not perfect here; ts is ms; we bucket by grouping ts
        q = q.group_by(table.ts).order_by(table.ts.asc())

    rows = q.all()
    return {
        "mod": mod,
        "values": [
            {"ts": r.ts, "datetime": ts_to_bj(r.ts).isoformat(), "value": round(float(r.v), 4)}
            for r in rows
        ]
    }


@app.get("/api/metrics/cpu")
def cpu_history(db: Session = Depends(get_db)):
    ts_max = db.query(func.max(PrefTsar.ts)).scalar()
    ts_min = db.query(func.min(PrefTsar.ts)).scalar()
    if not ts_max:
        return {"values": []}

    q = db.query(
        PrefTsar.hostid,
        PrefTsar.ts,
        func.avg(PrefTsar.value).label("v"),
    ).filter(
        PrefTsar.mod == "cpu_usage",
        PrefTsar.ts >= ts_min,
        PrefTsar.ts <= ts_max,
    ).group_by(PrefTsar.hostid, PrefTsar.ts).order_by(PrefTsar.ts.asc()).all()

    return {
        "values": [
            {
                "ts": r.ts,
                "datetime": ts_to_bj(r.ts).isoformat(),
                "hostid": r.hostid,
                "value": round(float(r.v), 2),
            }
            for r in q
        ]
    }


@app.get("/api/metrics/memory")
def memory_history(db: Session = Depends(get_db)):
    ts_min = db.query(func.min(PrefTsar.ts)).scalar()
    ts_max = db.query(func.max(PrefTsar.ts)).scalar()
    if not ts_max:
        return {"values": []}

    q = db.query(
        PrefTsar.mod,
        PrefTsar.ts,
        func.avg(PrefTsar.value).label("v"),
    ).filter(
        PrefTsar.mod.in_(["mem_used", "mem_free", "mem_buff", "mem_cache"]),
        PrefTsar.ts >= ts_min,
        PrefTsar.ts <= ts_max,
    ).group_by(PrefTsar.mod, PrefTsar.ts).order_by(PrefTsar.ts.asc()).all()

    return {
        "values": [
            {
                "ts": r.ts,
                "datetime": ts_to_bj(r.ts).isoformat(),
                "mod": r.mod,
                "value": round(float(r.v), 2),
            }
            for r in q
        ]
    }


@app.get("/api/metrics/load")
def load_history(db: Session = Depends(get_db)):
    ts_min = db.query(func.min(PrefTsar.ts)).scalar()
    ts_max = db.query(func.max(PrefTsar.ts)).scalar()
    if not ts_max:
        return {"values": []}

    q = db.query(
        PrefTsar.mod,
        PrefTsar.ts,
        func.avg(PrefTsar.value).label("v"),
    ).filter(
        PrefTsar.mod.in_(["load1", "load5", "load15"]),
        PrefTsar.ts >= ts_min,
        PrefTsar.ts <= ts_max,
    ).group_by(PrefTsar.mod, PrefTsar.ts).order_by(PrefTsar.ts.asc()).all()

    return {
        "values": [
            {
                "ts": r.ts,
                "datetime": ts_to_bj(r.ts).isoformat(),
                "mod": r.mod,
                "value": round(float(r.v), 2),
            }
            for r in q
        ]
    }


@app.get("/api/metrics/disk")
def disk_history(db: Session = Depends(get_db)):
    ts_min = db.query(func.min(DiskTsar.ts)).scalar()
    ts_max = db.query(func.max(DiskTsar.ts)).scalar()
    if not ts_max:
        return {"values": []}

    q = db.query(
        DiskTsar.mod,
        DiskTsar.ts,
        func.avg(DiskTsar.value).label("v"),
    ).filter(
        DiskTsar.mod.in_(["sda_rqm", "sdb_read", "sdc_write", "sdd_avgrq", "sde_await"]),
        DiskTsar.ts >= ts_min,
        DiskTsar.ts <= ts_max,
    ).group_by(DiskTsar.mod, DiskTsar.ts).order_by(DiskTsar.ts.asc()).all()

    return {
        "values": [
            {
                "ts": r.ts,
                "datetime": ts_to_bj(r.ts).isoformat(),
                "mod": r.mod,
                "value": round(float(r.v), 2),
            }
            for r in q
        ]
    }


@app.get("/api/metrics/distribution")
def metric_distribution(db: Session = Depends(get_db)):
    ts_max = db.query(func.max(PrefTsar.ts)).scalar()
    if not ts_max:
        return {"tags": []}
    rows = db.query(
        PrefTsar.tag,
        func.count(PrefTsar.id).label("cnt"),
    ).filter(PrefTsar.ts == ts_max).group_by(PrefTsar.tag).all()
    return {"tags": [{"tag": r.tag, "count": r.cnt} for r in rows]}


@app.get("/api/metrics/list")
def metric_list(db: Session = Depends(get_db)):
    mods = db.query(ModDetail).order_by(ModDetail.type_, ModDetail.mod).all()
    return [
        {
            "mod": m.mod,
            "type": m.type_,
            "desc": m.desc,
            "unit": m.unit,
            "tag": m.tag,
        }
        for m in mods
    ]

@app.get("/api/hosts/distribution")
def host_distribution(db: Session = Depends(get_db)):
    by_model = db.query(HostDetail.model, func.count(HostDetail.hostid)).group_by(HostDetail.model).all()
    by_loc = db.query(HostDetail.location1, func.count(HostDetail.hostid)).group_by(HostDetail.location1).all()
    return {
        "by_model": [{"model": r[0], "count": r[1]} for r in by_model],
        "by_location": [{"location": r[0], "count": r[1]} for r in by_loc],
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
