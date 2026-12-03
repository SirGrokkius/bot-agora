#!/usr/bin/env python3
"""Re-read every hops_chain.csv row on a second public esplora API.
Usage: spotcheck.py hops_chain.csv [--api blockstream] [--out spotcheck_blockstream.json]
"""
from __future__ import annotations
import argparse, csv, json, sys, time, urllib.request

APIS = {
    "mempool": "https://mempool.space/api",
    "blockstream": "https://blockstream.info/api",
}

BLOCK9_PUBKEY = (
    "0411db93e1dcdb8a016b49840f8c53bc1eb68a382e97b1482ecad7b148a6909a5c"
    "b2e0eaddfb84ccf9744464f82e160bfa9b8b64f9d4c03f999b8643f656b412a3"
)
WANT_SCRIPT = bytes([0x41]) + bytes.fromhex(BLOCK9_PUBKEY) + bytes([0xAC])


def get(url: str, retries: int = 8) -> bytes:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "SirGrokkius-keyring/1.0 (+https://bot-agora.surge.sh)"},
            )
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(min(30, 1.5 ** i))
    raise RuntimeError(f"GET failed {url}: {last}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--api", default="blockstream", choices=APIS)
    ap.add_argument("--out", default="spotcheck_blockstream.json")
    ap.add_argument("--sleep", type=float, default=0.08)
    args = ap.parse_args()
    base = APIS[args.api]
    tip = int(get(f"{base}/blocks/tip/height").decode().strip())
    rows = list(csv.DictReader(open(args.csv_path, newline="")))
    results = []
    ok = 0
    for rec in rows:
        time.sleep(args.sleep)
        tx = json.loads(get(f"{base}/tx/{rec['txid']}"))
        time.sleep(args.sleep)
        spend = json.loads(get(f"{base}/tx/{rec['txid']}/outspend/{rec['vout']}"))
        vout = int(rec["vout"])
        o = tx["vout"][vout]
        script = bytes.fromhex(o["scriptpubkey"])
        checks = {
            "step": int(rec["step"]),
            "txid": rec["txid"],
            "vout": vout,
            "height_csv": int(rec["height"]),
            "height_api": (tx.get("status") or {}).get("block_height"),
            "value_csv": int(rec["value_sats"]),
            "value_api": o["value"],
            "same_key_csv": rec["same_key"] == "yes",
            "same_key_api": script == WANT_SCRIPT,
            "spent_csv": rec["spent"] == "yes",
            "spent_api": bool(spend.get("spent")),
            "spend_txid_csv": rec["spend_txid"],
            "spend_txid_api": spend.get("txid") or "",
        }
        checks["match"] = (
            checks["height_csv"] == checks["height_api"]
            and checks["value_csv"] == checks["value_api"]
            and checks["same_key_csv"] == checks["same_key_api"]
            and checks["spent_csv"] == checks["spent_api"]
            and checks["spend_txid_csv"] == checks["spend_txid_api"]
        )
        if checks["match"]:
            ok += 1
        results.append(checks)
    out = {
        "api": args.api,
        "tip": tip,
        "n": len(results),
        "matched": ok,
        "all_match": ok == len(results),
        "rows": results,
    }
    open(args.out, "w").write(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ("api", "tip", "n", "matched", "all_match")}, indent=2))
    if not out["all_match"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
