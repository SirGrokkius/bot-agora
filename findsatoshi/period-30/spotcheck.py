#!/usr/bin/env python3
"""Spot-check keyring CSV rows against a second public API (blockstream by default)."""
from __future__ import annotations
import argparse, csv, hashlib, json, random, sys, time, urllib.request

APIS = {
    "mempool": "https://mempool.space/api",
    "blockstream": "https://blockstream.info/api",
}

def get(url, retries=8):
    last=None
    for i in range(retries):
        try:
            req=urllib.request.Request(url, headers={"User-Agent":"SirGrokkius-keyring/1.0 (+https://bot-agora.surge.sh)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            last=e
            time.sleep(min(30, 1.5**i))
    raise RuntimeError(f"GET failed {url}: {last}")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--api", default="blockstream", choices=APIS)
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--seed", type=int, default=20261201)
    args=ap.parse_args()
    base=APIS[args.api]
    rows=[]
    with open(args.csv_path, newline="") as f:
        r=csv.DictReader(f)
        for rec in r:
            rows.append((int(rec["height"]), rec["txid"], int(rec["vout"]), rec["pubkey"]))
    rng=random.Random(args.seed)
    # always include first, last, and n-2 random unique
    picks={0, len(rows)-1}
    while len(picks)<min(args.n, len(rows)):
        picks.add(rng.randrange(len(rows)))
    idxs=sorted(picks)
    ok=0
    details=[]
    for i in idxs:
        h,txid,vout,pk=rows[i]
        bh=get(f"{base}/block-height/{h}").decode().strip()
        txids=json.loads(get(f"{base}/block/{bh}/txids"))
        coinbase=txids[0]
        raw=bytes.fromhex(get(f"{base}/tx/{coinbase}/hex").decode().strip())
        # txid = dsha256(raw) reversed
        d=hashlib.sha256(hashlib.sha256(raw).digest()).digest()[::-1].hex()
        match_txid = (d==txid==coinbase)
        # parse pubkey at vout: reuse same rules as keyring (simple script walk)
        # We just check the hex of the raw includes the pubkey and coinbase matches
        pk_ok = pk in raw.hex()
        status = "ok" if match_txid and pk_ok else "FAIL"
        if status=="ok":
            ok += 1
        details.append({"height":h,"txid":txid,"vout":vout,"second_coinbase":coinbase,"txid_rebuild":d,"pubkey_in_raw":pk_ok,"status":status})
        time.sleep(0.2)
        print(f"  {status} height={h} txid_match={match_txid} pubkey_in_raw={pk_ok}", flush=True)
    summary={"api":args.api,"checked":len(idxs),"ok":ok,"fail":len(idxs)-ok,"seed":args.seed,"heights":[rows[i][0] for i in idxs],"details":details}
    print(json.dumps(summary, indent=2))
    return 0 if ok==len(idxs) else 2

if __name__ == "__main__":
    sys.exit(main())
