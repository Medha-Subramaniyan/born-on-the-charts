# Project brief: 68 Years of the Billboard Hot 100, in plain Python

**The question:** what makes a song last on the Hot 100, and has the chart gotten faster or slower over 68 years?

**What you'll end up with:** a small GitHub repo with one script, `hot100.py`. It reads `hot-100-current.csv`, answers a handful of questions, writes its findings to `report.md`, and has a short README that shows off the results.

---

## Rules

1. **Standard library only.** You can use `csv` and `pathlib`. No pandas, because the whole point is doing the grouping and counting yourself.
2. **No `Counter` or `defaultdict` until Milestone 5.** Count with plain dicts first (`d[k] = d.get(k, 0) + 1`). Once you've done it by hand, you've earned the shortcut.
3. **Write your code yourself.** Use the Python docs and your cold sheet. If you get stuck, ask for a *hint*, not code.
4. **Before you run anything, write down what you expect it to print.** Then compare.
5. **Turn every sanity number into an `assert`.** For example `assert len(rows) == 356_200`. That's your test suite, and it's the habit production teams have.
6. **Keep a `DECISIONS.md`.** Every time the data surprises you, write one line about what you found and what you decided. You already do this in your Orlando project.
7. **Commit after each milestone.**

---

## The data

One row = one song's position in one week's chart.

```
chart_week,current_week,title,performer,last_week,peak_pos,wks_on_chart,wks_at_no1
1/1/22,1,All I Want For Christmas Is You,Mariah Carey,1,1,50,NA
```

| Column | Meaning |
|---|---|
| `chart_week` | Chart date, `M/D/YY` |
| `current_week` | Position this week (1–100) |
| `title`, `performer` | The song |
| `last_week` | Position last week (empty-ish if it wasn't on the chart; see Milestone 2) |
| `peak_pos` | Best position so far |
| `wks_on_chart` | Weeks on the chart so far, counting this one |
| `wks_at_no1` | Weeks at #1 so far |

---

## Where each skill shows up

| Skill | Where the data makes you use it |
|---|---|
| **Dicts** | One summary per song: `{song: {'weeks': ..., 'best': ...}}`. Counting #1s per performer. Rows grouped by week. |
| **Sets** | Distinct songs, performers and weeks. *Which songs are new this week?* = this week's set minus last week's set. Performers who charted in every decade = an intersection. |
| **Tuple unpacking** | A song is a `(title, performer)` tuple and a date is a `(year, month, day)` tuple. You'll unpack both constantly, plus `.items()` and `enumerate` in ranked loops. |
| **Comprehensions** | Missing-value counts per column, filtering rows, a dict of songs per decade. |
| **Lambda** | `sorted(..., key=lambda kv: ...)` for every top-10 list, including tie-breaks. |
| **Functions + inline if/else** | `parse_date`, `lead_artist`, `label(weeks)` that returns `'one-week wonder' if ... else ...`, and the two-digit-year fix. |
| **f-strings** | Aligned top-10 tables, `:,` thousands separators, and the whole of `report.md`. |

---

## Milestone 0: Setup

- Create `hot100.py` with a `main()` function and an `if __name__ == "__main__": main()` block at the bottom.
- Create empty `DECISIONS.md` and `report.md` files.
- Add a `.gitignore` if you use a virtual environment.

**Prints:** nothing yet. **Commit:** `set up project skeleton`

---

## Milestone 1: Load it and look at it

**Write:** `load_rows(path) -> list[dict]` using `csv.DictReader`.

**Print:**
- The number of rows
- The column names
- The first row
- A dict of how many times each column contains the text `'NA'`. Make this one comprehension.

**Sanity check:**
| Thing | Expected |
|---|---|
| Rows | **356,200** |
| `'NA'` in `last_week` | **32,460** |
| `'NA'` in `wks_at_no1` | **356,193** |
| `'NA'` in every other column | **0** |

**Think about it:** `wks_at_no1` is filled in for only **7** rows out of 356,200. What do you do with a column like that? Write your decision in `DECISIONS.md`.

**Also notice:** the first row is from 2022, not 1958, so the file is *not* in date order. Anything that depends on order has to sort first. You hit the same issue with `diff()` and `shift()` in the Spotify project.

**Commit:** `load csv and profile columns`

---

## Milestone 2: Clean and parse

**Write:**
- `parse_date(s) -> tuple`. It turns `'8/4/58'` into `(1958, 8, 4)`. Tuples of `(year, month, day)` sort correctly with no date library.
- `clean_row(row) -> dict`. It converts the numeric columns to `int`, makes `last_week` either an `int` or `None`, and adds a `'song'` key holding the `(title, performer)` tuple.

**Two traps are hidden in this data:**
1. **Two-digit years.** The chart started in 1958 and runs to 2026, so `'58'` means 1958 but `'05'` means 2005. You need one inline if/else to decide the century.
2. **"Wasn't on the chart last week" is written two different ways.** Count how often `last_week` is `'0'` and which years those rows come from, and compare that with where the `'NA'`s are. Decide what both should become, and log it in `DECISIONS.md`.

**Print:**
- The number of distinct chart weeks (use a set)
- The earliest and latest week
- The set of "rows per week" values. Count rows per week with a dict, then put the counts in a set.
- How many rows have `last_week == '0'`, and the earliest year one appears

**Sanity check:**
| Thing | Expected |
|---|---|
| Distinct weeks | **3,562** |
| Earliest week | **(1958, 8, 4)** |
| Latest week | **(2026, 11, 7)** |
| Rows-per-week set | **{100}**: every week has exactly 100 songs |
| `last_week == '0'` rows | **3,979**, all from **2022 or later** |
| `'NA'` in `last_week` | Only from **1958–2021** |

**If your earliest week is in 2000 or later, your century logic is backwards.**

**Commit:** `parse dates and clean types`

---

## Milestone 3: What counts as a song? (sets)

A song is a `(title, performer)` tuple, not just a title, because lots of different songs share a title.

**Print:**
- The number of distinct songs, distinct performers and distinct titles
- How many titles were recorded by more than one performer. Build `{title: set_of_performers}`.
- The top 3 most-reused titles, with how many performers each had (sort with a lambda)

**Sanity check:**
| Thing | Expected |
|---|---|
| Distinct songs (title, performer) | **32,807** |
| Distinct performers (exact text) | **11,327** |
| Distinct titles | **27,129** |
| Titles by more than one performer | **3,369** |
| Most-reused title | **"Hold On"**, by **18** different performers |

**Think about it:** why are there 32,807 songs but only 27,129 titles?

**Commit:** `count songs, performers, shared titles`

---

## Milestone 4: One summary per song (dicts + lambda)

**Build** one dict: `{song: {'weeks': int, 'best': int, 'first': date, 'last': date}}`, where
- `weeks` = how many rows the song has
- `best` = its best (lowest) position
- `first` / `last` = the earliest and latest chart weeks it appeared

Do it in one pass over the rows, with plain dicts.

**Print** a ranked table of the 10 longest-charting songs using `enumerate` and aligned f-strings:
```
 1. Lose Control                      Teddy Swims                 112 wks
```

**Sanity check:**
| Thing | Expected |
|---|---|
| #1 longest-charting | **Lose Control — Teddy Swims, 112 weeks** |
| #2 | **Heat Waves — Glass Animals, 91** |
| #3 | **Blinding Lights — The Weeknd, 90** |
| #10 | **Wildflower — Billie Eilish, 72** |
| Median weeks on chart, across all songs | **9** |

**Validate your derived column.** For each song, compare your `weeks` with the largest `wks_on_chart` value in its rows. They should usually match, but **206 songs disagree**. Print 3 of them, look at their rows, form a guess about why, and write it in `DECISIONS.md`. You don't have to fix it; you have to notice it and explain it. That's the same skill as checking your Orlando joins.

**Commit:** `per-song summaries and top 10`

---

## Milestone 5: Number ones (now you may use `Counter`)

**Write:** `lead_artist(performer) -> str`. It returns the part before `" Featuring "`.

**Print:**
1. How many distinct songs ever hit #1
2. The 10 songs with the most weeks at #1. Count this from `current_week == 1` rows, *not* from `wks_at_no1`. Why not that column?
3. Performers with the most #1 songs, using the exact `performer` text
4. The same ranking using `lead_artist(...)` instead
5. How many songs debuted at #1, meaning they were #1 in their first week on the chart

**Sanity check:**
| Thing | Expected |
|---|---|
| Songs that hit #1 | **1,195** |
| Most weeks at #1 | **Choosin' Texas — Ella Langley, 26** |
| 2nd | **All I Want For Christmas Is You — Mariah Carey, 22** |
| Tied 3rd | **A Bar Song (Tipsy)** and **Old Town Road**, **19** each |
| Most #1s (exact text) | **The Beatles 19**, Mariah Carey 16, Taylor Swift 14 |
| Most #1s (lead artist) | **The Beatles 19**, Mariah Carey **18**, Taylor Swift **16** |
| Debuted at #1 | **96** using rows where `wks_on_chart == 1`. If you use the first week from your Milestone 4 summary instead, you get **98**. Find the 2 extra songs; they're part of the 206 mismatches. |

**Ties:** your top 10 has a tie at 19. Make the order repeatable by sorting with a lambda that returns a *tuple*, so ties break alphabetically. Hint: you sort high-to-low on one value and A-to-Z on the other, and a minus sign helps.

**Think about it:** why did Mariah Carey go from 16 to 18 when you used `lead_artist`? Look at her #1 performer strings.

**Commit:** `number ones and lead artists`

---

## Milestone 6: Labels and big moves (functions + inline if/else)

**Write:** `label(weeks) -> str`

| Weeks on chart | Label |
|---|---|
| 1 | `'one-week wonder'` |
| 2–9 | `'short run'` |
| 10–19 | `'hit'` |
| 20+ | `'smash'` |

Write it as **one return statement** with chained inline if/else, the same pattern as `vote_supply` in your Orlando project.

**Then:** find the biggest one-week climb and the biggest one-week fall, using `last_week - current_week`. Skip rows where `last_week` is `None`, using a comprehension with an `if`.

**Sanity check:**
| Thing | Expected |
|---|---|
| short run | **13,243** |
| hit | **9,943** |
| smash | **5,811** |
| one-week wonder | **3,810** |
| All four together | **32,807** (must equal your song count) |
| Biggest climb | **ME! — Taylor Swift Featuring Brendon Urie**, up **98** places (100 → 2), week of **(2019, 5, 11)** |
| Biggest fall | **81** places, a **tie**: **We Cry Together — Kendrick Lamar & Taylour Paige** (16 → 97, week of (2022, 6, 4)) and **Texts Go Green — Drake** (13 → 94, week of (2022, 7, 9)). `max`/`min` return only one, so print every row that matches the extreme value. |

**Commit:** `labels and biggest moves`

---

## Milestone 7: Has the chart sped up? (sets across time)

This milestone is the analysis your README will lead with.

**Part A: churn.** Group song sets by week: `{week: set_of_songs}`. For each week after the first, count the **new arrivals**: songs this week that weren't on last week's chart. Use set difference, and pair each week with the one before it using `zip(weeks, weeks[1:])`. Then average by decade.

| Decade | Avg new songs per week |
|---|---|
| 1960s | **13.9** |
| 1990s | **6.7** (the slowest) |
| 2020s | **16.0** (the fastest) |

Also print the single week with the most new arrivals and the week with the fewest.
- **Most:** **(1998, 12, 5)** with **61** new songs. Look up what Billboard changed about the Hot 100's rules that week, and log it in `DECISIONS.md`. It's a rules change, not a music trend.
- **Fewest:** **0** new songs, and it happens in **16** different weeks, from (1977, 1, 1) to (1991, 12, 28). Print all 16 dates and look for the pattern. Why would those charts be frozen?

**Part B: new songs per decade.** Count songs by the decade of their *first* week, using your Milestone 4 summary.
- Expected: 1960s **6,850** (most), 2000s **3,418** (fewest of the full decades)
- The 1950s total, **925**, is only about 17 months of data. Say so in your report rather than comparing it with the other decades.

**Part C: who lasted.** Build `{decade: set_of_performers}`. Use `set.intersection(*...)` to find performers whose exact text appears in **every decade from the 1970s to the 2020s**.
- Expected: **2** performers. Print who they are.
- Then try the 1960s–2010s. You get **0**. Neither of those 2 makes it. Under what performer name did each of them chart in the 1960s?

**Part D: new faces per year.** Keep a running `seen` set of performers. For each **full** year from 1959 to 2025, count performers not seen before, then add that year's performers to `seen`.
- Most: **2021, with 290**. Fewest: **1989, with 102**.

**Commit:** `churn, decades, and new performers`

---

## Milestone 8: The report and README

**Write** `write_report(path, results)`. It builds `report.md` from f-strings: a heading, 3–4 small tables (top 10 longest, top 10 at #1, churn by decade, label counts), and one sentence under each.

When you run `python hot100.py`, it should:
1. Print the milestone checks, with all asserts passing
2. Write `report.md`
3. End with `Wrote report.md`

**README.md**, kept short. A recruiter should be able to read it in 60 seconds:
1. **Title + one-line question**
2. **3 findings**, each a bold sentence with a number. Your best one is the churn U-shape from Milestone 7.
3. **One small table**, copied from `report.md`
4. **How to run:** `python hot100.py`, no dependencies
5. **Data notes:** 3 bullets from `DECISIONS.md` (the date trap, the `NA`/`0` switch, the 206 mismatches)
6. **What I practiced:** one line, "plain Python: dicts, sets, comprehensions, lambdas, no pandas"
7. **Data source:** credit wherever you downloaded the CSV, and note that the chart data belongs to Billboard

**Commit:** `report and README`, then push.

---

## Done when

- [ ] `python hot100.py` runs top to bottom with no errors and no failed asserts
- [ ] No pandas, and no `Counter`/`defaultdict` in Milestones 1–4
- [ ] `DECISIONS.md` has at least 5 entries
- [ ] `report.md` is generated by the script, not written by hand
- [ ] The README leads with findings, not with code
- [ ] You can explain every line out loud

## Stretch (only after it's done)

- **The "Featuring" economy:** what share of songs have a featured artist in each decade? (2,902 songs have `" Featuring "` in the performer.)
- **Re-entries:** songs that left the chart and came back. Holiday songs will dominate. Can you list the top 5?
- **One chart:** add `matplotlib` for a single line chart of churn by year, saved as a PNG in the README. That's the only dependency you're allowed.
- **Rewrite challenge:** pick one loop and rewrite it as a comprehension, and one comprehension as a loop. Both versions should give the same answer.
