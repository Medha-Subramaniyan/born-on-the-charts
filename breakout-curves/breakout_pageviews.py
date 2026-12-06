# Wikipedia pageviews around each artist's breakout.
# Run: pip3 install requests pandas matplotlib && python3 breakout_pageviews.py
import time
import requests
import pandas as pd
import matplotlib.pyplot as plt

H = {"User-Agent": "BreakoutCurves/0.1 (personal research project)"}
ARTISTS = ["Chappell_Roan", "Doechii", "Benson_Boone", "Ice_Spice", "Shaboozey"]


def pull(a):
    u = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
         f"en.wikipedia/all-access/user/{a}/daily/20180101/20261112")
    for k in range(5):
        r = requests.get(u, headers=H, timeout=30)
        if r.status_code != 429:
            break
        time.sleep(5 * (k + 1))
    r.raise_for_status()
    return pd.Series({pd.to_datetime(i["timestamp"][:8]): i["views"] for i in r.json()["items"]})


df = pd.DataFrame({a.replace("_", " "): pull(a) for a in ARTISTS})
df.to_csv("pageviews.csv")

# Blow-up date (same rule for everyone): first day the 7-day average is
# >= 5x the median of the previous year AND >= 2,000 views/day.
# If the page is brand new (under 14 days of history), hitting 2,000/day counts on its own.
fig, ax = plt.subplots(figsize=(11, 6))
for name in df:
    s = df[name].dropna()
    avg = s.rolling(7, min_periods=1).mean()
    base = s.rolling(365, min_periods=14).median().shift(1)
    jumped = (avg >= 5 * base) | base.isna()
    hits = avg[jumped & (avg >= 2000)]
    if hits.empty:
        print(f"{name}: no breakout found")
        continue
    d0 = hits.index[0]

    win = avg[d0 - pd.Timedelta(days=365): d0 + pd.Timedelta(days=180)]
    x = (win.index - d0).days
    ax.plot(x, win / avg[d0] * 100, label=f"{name} ({d0.date()})")

    pre = avg.get(d0 - pd.Timedelta(days=365))
    if pre is None or pd.isna(pre):
        print(f"{name}: blow-up {d0.date()} | no Wikipedia page a year before (true overnight?)")
    else:
        print(f"{name}: blow-up {d0.date()} | views 1yr before were {pre / avg[d0] * 100:.0f}% of blow-up level")

ax.axvline(0, color="grey", ls="--")
ax.set_yscale("log")
ax.set_xlabel("Days from blow-up")
ax.set_ylabel("7-day avg pageviews (blow-up = 100, log scale)")
ax.set_title("Slow burn or overnight? Wikipedia attention around breakout")
ax.legend()
plt.tight_layout()
plt.savefig("breakout_curves.png", dpi=150)
print("Saved breakout_curves.png")