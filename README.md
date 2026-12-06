# Born on the Charts

**The top Billboard Hot 100 songs for any month since 1958.**

Pick a month and a year, and the dashboard shows the five songs that ruled the chart that month, how each one climbed and fell week by week, and the month's #1 with its points, peak and weeks on the chart.

**[View it on Tableau Public →](https://public.tableau.com/shared/FN5QY9NSD)**

<!-- Screenshots: save them as docs/dashboard-desktop.png and docs/dashboard-phone.png, then remove these comment markers.
<p>
  <img src="docs/dashboard-desktop.png" alt="Desktop dashboard for December 2015: Adele's Hello at #1, the top 5 list with album covers, and the weekly chart position lines" width="72%">
  <img src="docs/dashboard-phone.png" alt="The same dashboard in its phone layout" width="24%">
</p>
-->

---

## How a month is scored

The Hot 100 is weekly, but people think in months. To rank songs for a month:

1. **Each week, a song earns `101 − its chart position`.** #1 earns 100 points, #100 earns 1.
2. **Points are added up across the month's weekly charts.** A song that held #1 for all four weeks scores 400.
3. **The five highest totals are that month's top 5.**

**Ties.** Two songs tie for #1 in 51 of the 820 months. November 1966 is one: "Last Train to Clarksville" and "Poor Side of Town" both scored 390. A tie-breaker adds a tiny fraction, weighted toward later weeks, so the song that was higher at the end of the month wins. That fraction is always under one point, so it never reorders songs with different scores. The dashboard still shows the whole-number points.

## The data

| | |
|---|---|
| Source | Billboard Hot 100 weekly charts, from the [UT Data `rwd-billboard-data`](https://github.com/utdata/rwd-billboard-data) repository |
| Range | 4 August 1958 to 7 November 2026 |
| Size | 356,200 rows (3,562 weeks × 100 positions), 32,807 distinct songs |
| Album art | 2,578 covers, one for every song that reaches a monthly top 5 |

Two cleaning problems mattered most:

- **Two-digit years.** Dates come as `M/D/YY`, so `58` has to become 1958 and `05` has to become 2005.
- **"Not on the chart last week" is written two ways.** It is `NA` before 2022 and `0` from 2022 on.

### Album covers

[`fetch_covers.py`](fetch_covers.py) looks up each song in the free iTunes Search API. A cover is kept only when **both** the artist and the title match, because a blank cover is better than the wrong one. Matching works on normalised names, so these all count as the same artist:

| Billboard | iTunes |
|---|---|
| Beyonce | Beyoncé |
| The 4 Seasons | The Four Seasons |
| Ke$ha | Kesha |
| Daryl Hall John Oates | Daryl Hall & John Oates |

A small alias table handles renames the normalising can't, such as Lady Antebellum → Lady A.

2,572 covers come from iTunes. The other 6 songs aren't returned by its search at all, so their covers were looked up by hand in the Deezer API.

## Design

The layout was designed in Figma first. The cards, vinyl record and dropdown wells are exported as one background image per device, and Tableau's sheets, filters and text float on top at fixed coordinates.

There are two hand-built layouts:

- **Desktop:** 1200 × 800
- **Phone:** 375 wide, stacked into a single scrolling column

## Repository

| File | What it is |
|---|---|
| `hot-100-current.csv` | Raw weekly chart data |
| `py.ipynb` | Loading, cleaning and profiling in plain Python (standard library only), ending with the export for Tableau |
| `hot100_tableau.csv` | Cleaned export: ISO dates, year, month, rank, and a `song` label used to join the covers |
| `fetch_covers.py` | Album-cover lookup |
| `covers.csv` | Lookup results: cover URL plus the matched title and artist for checking |
| `bg-desktop.png`, `bg-phone.png` | Dashboard backgrounds exported from Figma |
| `PROJECT_BRIEF.md` | The milestone plan the Python part was built against |
| `breakout-curves/` | A side experiment: Wikipedia pageviews around five artists' breakouts |

## Reproduce it

You need Python 3. The main project uses only the standard library; `breakout-curves/` needs `requests`, `pandas` and `matplotlib`.

1. **Clean and export the data.** Run `py.ipynb` from top to bottom. It writes `hot100_tableau.csv`.
2. **Fetch the covers.**

   ```bash
   python fetch_covers.py            # about 2 hours: iTunes allows about 20 requests a minute
   python fetch_covers.py --retry    # re-check rows that are blank or look mismatched
   ```

   The first command saves as it goes, so it can be stopped and restarted.
3. **Build the dashboard.** In Tableau, relate `hot100_tableau.csv` and `covers.csv` on `song`, then give `cover_url` the **Image Role → URL**.

## Built with

- **Python:** the standard library, with `csv` and `urllib`
- **Tableau Public:** parameters, sets, table calculations, image role and device layouts
- **Figma:** layout and background art
