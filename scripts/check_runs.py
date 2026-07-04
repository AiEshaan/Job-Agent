import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agents.runner import _active_runs, get_run_status
from db import get_sqlite_connection

print(f"Active runs in memory: {len(_active_runs)}")
for k, v in _active_runs.items():
    print(f"  {k}: status={v['status']}, graph_name={v['graph_name']}")

run_id = "491a299e-7aba-4a89-8b60-d814f22f2555"
print(f"\nget_run_status('{run_id[:8]}...'):")
result = get_run_status(run_id)
print(f"  result keys: {list(result.keys())}")
print(f"  status: {result.get('status', result.get('error'))}")

print(f"\nDB query for same run_id:")
conn = get_sqlite_connection()
cursor = conn.cursor()
cursor.execute("SELECT run_id, status FROM agent_runs WHERE run_id = ?", (run_id,))
row = cursor.fetchone()
if row:
    print(f"  Found: status={dict(row)['status']}")
else:
    print("  NOT FOUND in DB")
conn.close()
