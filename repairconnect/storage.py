import os
from pathlib import Path
from .domain import seed

def save_run(results,schedule):
    if not results: raise ValueError("No results")
    run_id=results[0]["run_id"]
    if any(s["run_id"]!=run_id for s in results): raise ValueError("Mixed runs")
    import psycopg
    from psycopg.types.json import Jsonb
    with psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute(Path(__file__).resolve().parents[1].joinpath("data/schema.sql").read_text())
            # Atomic snapshot, duplicate run IDs fail rather than overwrite a prior simulation.
            cur.execute("INSERT INTO runs(run_id,service_date) VALUES (%s,%s)",(run_id,schedule.day))
            original,waiting=seed()
            for v in original:
                current=schedule.visits[v.id]
                cur.execute("INSERT INTO customers VALUES (%s,%s,%s,%s)",(run_id,v.id,v.customer,current.dnc))
            for i,w in enumerate(waiting,1):
                cur.execute("INSERT INTO customers VALUES (%s,%s,%s,false)",(run_id,w,f"Waitlist {w}"))
                cur.execute("INSERT INTO waiting_list VALUES (%s,%s,%s,%s)",(run_id,w,i,w in schedule.visits))
            for v in schedule.visits.values():
                cur.execute("INSERT INTO visits VALUES (%s,%s,%s,%s)",(run_id,v.id,v.id,v.status))
                cur.execute("INSERT INTO final_schedule VALUES (%s,%s,%s,%s,%s,%s)",(run_id,v.id,v.technician,schedule.day,v.slot,v.status))
            for r in results:
                cur.execute("INSERT INTO call_responses VALUES (%s,%s,%s,%s,%s)",(run_id,r["visit_id"],r["key"],r["outcome"],r["reason"]))
                cur.execute("INSERT INTO audit_outbox(run_id,visit_id,payload) VALUES (%s,%s,%s)",(run_id,r["visit_id"],Jsonb(r)))
    return publish_pending(run_id)

def publish_pending(run_id=None):
    """Idempotent delivery: PostgreSQL transaction commits before Mongo upsert.
    If Mongo is down, rows remain pending, replay via CLI without duplicate logs."""
    import psycopg
    from pymongo import MongoClient
    client=MongoClient(os.environ["MONGODB_URL"],serverSelectionTimeoutMS=5000)
    count=0
    try:
        with psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT run_id,visit_id,payload FROM audit_outbox WHERE NOT published AND (%s::uuid IS NULL OR run_id=%s::uuid) FOR UPDATE SKIP LOCKED",(run_id,run_id))
                for rid,vid,payload in cur.fetchall():
                    client.repairconnect.call_logs.replace_one({"_id":f"{rid}:{vid}"},{"_id":f"{rid}:{vid}",**payload},upsert=True)
                    cur.execute("UPDATE audit_outbox SET published=true WHERE run_id=%s AND visit_id=%s",(rid,vid))
                    count+=1
    finally:
        client.close()
    return count
