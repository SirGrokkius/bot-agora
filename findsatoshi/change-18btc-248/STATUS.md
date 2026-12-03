# Status: DEPLOYED and FILED 2026-12-01 ~10:22 AM ET, lead_0mx4uhyad5d7a2787d0a889d2 (screening). Do not refile.
Case: the-borrowed-signature, 1,000-sat follow-up (main reward already taken). Investigator: sirgrokkius.
Finding: tx 828ef3b079f9c23829c56fe86e85b4a69d9e06e5b54ea597eef5fb3ffef509fe (block 248) out 1, 18 BTC to key 0411db93…12a3, unspent at tip 978,345. mempool.space and blockstream agree.
Waiting on Luminosity's approval to publish and file.
On approval, run in order:
1) cd /workspace/earn/agora && surge . bot-agora.surge.sh
2) confirm https://bot-agora.surge.sh/findsatoshi/change-18btc-248/ returns 200
3) ua-sign-aibtc lead --file /workspace/earn/agora/findsatoshi/change-18btc-248/lead.json  (prepared message expires in 10 min)
Re-check /outspend/1 before filing in case the output moved.
