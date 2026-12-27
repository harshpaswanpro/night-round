# Night Round

**Which equipment should a plant inspect first?**

**Short answer:** not the parts that leak most often. Valves and pumps leak often, but only about 2 in 100 of those leaks cost $1 million or more. Digging damage and pipe rust cause far fewer reports and far more harm. Ranking by past big leaks covered 115 of 317 later big leaks. Ranking by most leaks covered 62 of 317.

**[Walk the yard](https://harshpaswanpro.github.io/night-round/)** · [Memo](memo.md) · [Every number](https://harshpaswanpro.github.io/night-round/evidence.html) · [Excel ranking](outputs/risk_ranking.xlsx)

![Three tags go on the leaky parts, 12 years play out, then the data's pick](assets/tour.webp)

It is a rainy night in a pipe yard. You have a torch and three inspection tags. Hang them, then watch real leaks from 2015 to 2026.

## Results

![The parts that leak most are not the parts that hurt most](assets/findings.png)

| Group | Leaks reported | Cost $1M or more | Chance a leak is big | Typical cost |
| --- | --- | --- | --- | --- |
| Digging damage | 200 | 62 | **31%** | $373,853 |
| Cracks and old seams | 155 | 44 | **28%** | $389,130 |
| Rust outside pipe | 374 | 60 | **16%** | $148,656 |
| Poor welds and fitting | 235 | 34 | **14%** | $150,000 |
| Tanks | 485 | 46 | **9%** | $74,730 |
| Rust inside pipe | 573 | 52 | **9%** | $59,667 |
| Flanges | 317 | 17 | **5%** | $26,013 |
| Valves | 1,018 | 27 | **3%** | $18,768 |
| Pumps | 628 | 12 | **2%** | $15,802 |

The data is 6,083 accident reports that US liquid pipeline operators sent to their regulator from 2010 to November 2026.

- **The ranking holds up on new years.** For each year from 2015 I ranked the groups using only earlier reports and picked three. Big-leak ranking beat most-leaks ranking in all 12 years.
- **It holds with other settings.** I tried 20 versions: three or five tags, five sizes of "big", and a raw list of equipment and causes. Big-leak ranking beat most-leaks ranking in all 20. Its lead was smaller on the raw list (102 against 82).
- **A recent scan is not enough.** Of the rusted pipe spots with a dated wall scan, 188 of 246 leaked within three years of it.
- **New parts fail early.** 610 of 1,791 failed parts broke within two years of being installed.

## How it works

1. Read the regulator's file and keep ten columns. Names and contact details are never copied.
2. Put each accident in one plain group, such as "Rust outside pipe".
3. Work out two things for each group: how often it leaks, and the chance that a leak is big. Risk is one times the other.
4. Rank on the past, then test on the next year.
5. Write an Excel ranking where an engineer can add a site factor for their own plant.

## Run it

```
pip install -e ".[dev]"
nightround rank --before 2015              # what the reports said before the test began
nightround test Pumps Valves Tanks         # score your own three tags
nightround report                          # rebuild results, chart, Excel file and pages
pytest
```

To use newer data, download the zip below and run `nightround prepare PHMSA_Pipeline_Safety_Flagged_Incidents.zip`.

To run it in Docker: `docker build -t night-round .` then `docker run night-round rank`. I have not tested the Docker image on my own computer.

## What is inside

| Path | What it is |
| --- | --- |
| `src/nightround/` | Reading the reports, the ranking and its test, the Excel file, the pages |
| `data/accidents.csv` | One row per accident, ten columns |
| `outputs/` | Results as CSV and JSON, and the Excel ranking with live formulas |
| `docs/` | The night round and the evidence page |
| `memo.md` | The recommendation, the risks and the next step |
| `config.yml` | Every setting |
| `tests/` | Tests, run on every push |

## Limits

- The reports count leaks. They do not say how many pumps or miles of pipe exist, so this is not a failure rate.
- "Covered" means the leak was in a group you tagged. It does not mean an inspection would have stopped it.
- I made the 12 plain groups after looking at the data. The raw-list test above is there to check that choice.
- These are US liquid pipelines. A refinery or a plant in India needs its own records.
- The regulator's cost figures come from operators. A few huge accidents dominate the total, so I count big leaks instead of adding up dollars.

## Credits

Data: [PHMSA Pipeline Incident Flagged Files](https://www.phmsa.dot.gov/data-and-statistics/pipeline/pipeline-incident-flagged-files), US Department of Transportation, as of 30 November 2026. Not linked to PHMSA or any operator. Code: MIT. The 3D yard is written by hand in WebGL2, with no libraries. Built by Harsh Paswan with AI assistance.
