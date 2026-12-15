import asyncio, json, statistics, time, httpx
A = "http://localhost:8000"
P = {"amount": 9500, "category": "transfer", "hour": 3, "new_payee": 1, "collect_request": 1, "txn_last_hour": 8, "amount_vs_user_median": 14}
async def main(n=3000, conc=20):
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{A}/signup", json={"username": "load", "password": "correct-horse-1"})
        t = (await c.post(f"{A}/login", data={"username": "load", "password": "correct-horse-1"})).json()["access_token"]
        h = {"Authorization": f"Bearer {t}"}; lat = []; err = 0; sem = asyncio.Semaphore(conc)
        async def one():
            nonlocal err
            async with sem:
                s = time.perf_counter(); r = await c.post(f"{A}/score", json=P, headers=h); lat.append(time.perf_counter() - s); err += r.status_code != 200
        t0 = time.perf_counter(); await asyncio.gather(*[one() for _ in range(n)]); dt = time.perf_counter() - t0
    lat.sort(); out = dict(requests=n, concurrency=conc, errors=err, rps=round(n / dt, 1), p50_ms=round(statistics.median(lat) * 1e3, 1), p95_ms=round(lat[int(.95 * n)] * 1e3, 1), p99_ms=round(lat[int(.99 * n)] * 1e3, 1))
    json.dump(out, open("bench/load_results.json", "w"), indent=2); print(out)
asyncio.run(main())
