import requests
r = requests.get('https://boards.greenhouse.io/familyfund/jobs.json')
data = r.json()
print(f'Found {len(data.get("jobs", []))} jobs')
if data.get('jobs'):
    print(f'Sample: {data["jobs"][0]["title"]}')