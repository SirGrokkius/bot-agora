#!/usr/bin/env python3
"""Rebuild the block-9 coinbase P2PK hop chain and the spend status of each
same-key output, from a public esplora API.

Usage: hops.py [--api mempool|blockstream] [--out hops_chain.csv]

These outputs belong to a public key, not to a person. No key is labeled
with a name.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, sys, time, urllib.request
from datetime import datetime, timezone

APIS = {
    "mempool": "https://mempool.space/api",
    "blockstream": "https://blockstream.info/api",
}

# Block 9 coinbase (transaction 0 of that block). Verified via /block-height/9
# then /block/{hash}/txid/0.
BLOCK9_COINBASE = "0437cd7f8525ceed2324359c2d0ba26006d92d856a9c20fa0241106ee5a597c9"
# 65-byte uncompressed public key in that coinbase's scriptPubKey.
BLOCK9_PUBKEY = (
    "0411db93e1dcdb8a016b49840f8c53bc1eb68a382e97b1482ecad7b148a6909a5c"
    "b2e0eaddfb84ccf9744464f82e160bfa9b8b64f9d4c03f999b8643f656b412a3"
)

CSV_HEADER = [
    "step", "height", "txid", "vout", "value_sats", "same_key",
    "spent", "spend_txid", "spend_vin", "spend_height", "spend_time",
    "pubkey",
]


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


def dsha256(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def p2pk_script(pubkey_hex: str) -> bytes:
    pk = bytes.fromhex(pubkey_hex)
    if len(pk) != 65 or pk[0] != 0x04:
        raise SystemExit("expected a 65-byte uncompressed public key")
    return bytes([0x41]) + pk + bytes([0xAC])


def parse_outputs(raw: bytes):
    """Return (txid, outputs[(vout, value_sats, script)])."""
    i = 0
    i = 4  # version
    n = raw[i]; i += 1
    if n < 0xFD:
        vin_n = n
    elif n == 0xFD:
        vin_n = int.from_bytes(raw[i:i+2], "little"); i += 2
    elif n == 0xFE:
        vin_n = int.from_bytes(raw[i:i+4], "little"); i += 4
    else:
        vin_n = int.from_bytes(raw[i:i+8], "little"); i += 8
    for _ in range(vin_n):
        i += 32 + 4
        slen = raw[i]; i += 1
        if slen < 0xFD:
            pass
        elif slen == 0xFD:
            slen = int.from_bytes(raw[i:i+2], "little"); i += 2
        elif slen == 0xFE:
            slen = int.from_bytes(raw[i:i+4], "little"); i += 4
        else:
            slen = int.from_bytes(raw[i:i+8], "little"); i += 8
        i += slen
        i += 4
    n = raw[i]; i += 1
    if n < 0xFD:
        vout_n = n
    elif n == 0xFD:
        vout_n = int.from_bytes(raw[i:i+2], "little"); i += 2
    elif n == 0xFE:
        vout_n = int.from_bytes(raw[i:i+4], "little"); i += 4
    else:
        vout_n = int.from_bytes(raw[i:i+8], "little"); i += 8
    outs = []
    for v in range(vout_n):
        value = int.from_bytes(raw[v*0 + i:i+8], "little"); i += 8
        slen = raw[i]; i += 1
        if slen < 0xFD:
            pass
        elif slen == 0xFD:
            slen = int.from_bytes(raw[i:i+2], "little"); i += 2
        elif slen == 0xFE:
            slen = int.from_bytes(raw[i:i+4], "little"); i += 4
        else:
            slen = int.from_bytes(raw[i:i+8], "little"); i += 8
        script = raw[i:i+slen]; i += slen
        outs.append((v, value, script))
    txid = dsha256(raw)[::-1].hex()
    return txid, outs


def utc_iso(ts: int | None) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="mempool", choices=APIS)
    ap.add_argument("--out", default="hops_chain.csv")
    ap.add_argument("--sleep", type=float, default=0.08)
    args = ap.parse_args()
    base = APIS[args.api]
    want_script = p2pk_script(BLOCK9_PUBKEY)
    tip = int(get(f"{base}/blocks/tip/height").decode().strip())

    # Confirm the starting tx really is transaction 0 of block 9.
    block9_hash = get(f"{base}/block-height/9").decode().strip()
    coinbase_txid = get(f"{base}/block/{block9_hash}/txid/0").decode().strip()
    if coinbase_txid != BLOCK9_COINBASE:
        raise SystemExit(f"block 9 coinbase mismatch: {coinbase_txid}")

    rows = []
    txid = BLOCK9_COINBASE
    vout = 0
    for step in range(32):
        time.sleep(args.sleep)
        raw = bytes.fromhex(get(f"{base}/tx/{txid}/hex").decode().strip())
        got_txid, outs = parse_outputs(raw)
        if got_txid != txid:
            raise SystemExit(f"txid rebuild mismatch for {txid}: {got_txid}")
        info = json.loads(get(f"{base}/tx/{txid}"))
        # Cross-check JSON value/script against raw bytes.
        if len(info["vout"]) != len(outs):
            raise SystemExit(f"vout count mismatch {txid}")
        for (v, value, script), jout in zip(outs, info["vout"]):
            if jout["value"] != value or bytes.fromhex(jout["scriptpubkey"]) != script:
                raise SystemExit(f"raw/JSON mismatch {txid}:{v}")
        if vout >= len(outs):
            raise SystemExit(f"missing vout {txid}:{vout}")
        _, value, script = outs[vout]
        same = script == want_script
        time.sleep(args.sleep)
        spend = json.loads(get(f"{base}/tx/{txid}/outspend/{vout}"))
        status = info.get("status") or {}
        spend_status = spend.get("status") or {}
        row = {
            "step": step,
            "height": status.get("block_height"),
            "txid": txid,
            "vout": vout,
            "value_sats": value,
            "same_key": "yes" if same else "no",
            "spent": "yes" if spend.get("spent") else "no",
            "spend_txid": spend.get("txid") or "",
            "spend_vin": spend.get("vin") if spend.get("spent") else "",
            "spend_height": spend_status.get("block_height") or "",
            "spend_time": utc_iso(spend_status.get("block_time")),
            "pubkey": script[1:-1].hex() if same else script.hex(),
        }
        rows.append(row)
        if not same:
            break
        if not spend.get("spent"):
            break
        next_txid = spend["txid"]
        time.sleep(args.sleep)
        next_raw = bytes.fromhex(get(f"{base}/tx/{next_txid}/hex").decode().strip())
        got_next, next_outs = parse_outputs(next_raw)
        if got_next != next_txid:
            raise SystemExit(f"txid rebuild mismatch for {next_txid}: {got_next}")
        same_outs = [v for v, _, s in next_outs if s == want_script]
        if not same_outs:
            # Record that the spend exists but no further same-key output was found.
            break
        txid = next_txid
        vout = same_outs[0]

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEADER, lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(row)
        # trailing newline already from lineterminator on last row if rows else add
        if not rows:
            f.write("\n")
    data = open(args.out, "rb").read()
    digest = hashlib.sha256(data).hexdigest()
    unspent = [r for r in rows if r["spent"] == "no"]
    summary = {
        "api": args.api,
        "tip": tip,
        "block9_hash": block9_hash,
        "block9_coinbase": coinbase_txid,
        "pubkey": BLOCK9_PUBKEY,
        "rows": len(rows),
        "same_key_rows": sum(1 for r in rows if r["same_key"] == "yes"),
        "spent": sum(1 for r in rows if r["spent"] == "yes"),
        "unspent": len(unspent),
        "unspent_rows": unspent,
        "csv": args.out,
        "csv_bytes": len(data),
        "sha256": digest,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
