# StarCruiser Portable Dashboard — snapshot of v5.0

**Employment & Macroeconomic Exploration Tool**

A trimmed, self-contained copy of the R Shiny dashboard, frozen at v5.0
(2025-12-07). It exists so the dashboard can be handed to someone as a single
folder that runs from any working directory. The maintained dashboard is the one
under `../Dashboard/` (v9.0) — prefer that one unless you specifically need this
frozen snapshot.

## Data is NOT included

This snapshot ships **code only**, like the rest of the repository. The `Data/`
tree its loaders expect (`Data/FRED/`, `Data/LABOR_DYNAMICS/`, `Data/CATALOGS/`)
is git-ignored and is **not** part of this repository, so a fresh clone of this
folder will start and then report missing data.

To populate it, follow [`../data/MANIFEST.md`](../data/MANIFEST.md) — download the
public FRED and BLS JOLTS series listed there and arrange them as:

```
PortableDashboard/
  Data/
    FRED/            # economic time series CSVs
    LABOR_DYNAMICS/  # Beveridge curve, HP decomposition
    CATALOGS/        # master catalog
```

## Quick Start

### 1. Prerequisites

- R (version 4.0+): <https://cran.r-project.org/>
- RStudio (optional but recommended): <https://posit.co/downloads/>

### 2. Install required packages (first time only)

Open R or RStudio and run:

```r
source("install_packages.R")
```

This installs: shiny, shinydashboard, data.table, echarts4r, DT, lubridate, here

### 3. Launch

**Option A: Windows** — double-click `launch_dashboard.bat`

**Option B: From R/RStudio**

```r
setwd("path/to/PortableDashboard/Dashboard")
shiny::runApp()
```

**Option C: Command line**

```bash
cd PortableDashboard/Dashboard
Rscript -e "shiny::runApp()"
```

## Dashboard tabs (10)

1. **Overview** — key economic indicators and trends
2. **Inflation** — CPI/PCE analysis, components breakdown
3. **Employment** — unemployment, payrolls, sectoral employment
4. **Treasury** — yield curve analysis, rate spreads
5. **Geographic** — regional clustering and patterns
6. **Data Quality** — dataset validation and tier ratings
7. **Analysis** — time series comparisons, custom views
8. **Market Watch** — market indicators
9. **Labor Dynamics** — Beveridge curve, V/U ratio, HP filter decomposition
10. **Wages & Hours** — wage analysis, hours worked, real wages

## What the loaders expect

### FRED economic data

- **Inflation**: CPI, PCE, components (19 series)
- **Interest Rates**: Treasury yields, Fed Funds, spreads (47 series)
- **Employment**: unemployment, payrolls, sectoral employment (31 series)
- **JOLTS**: job openings, hires, separations, quits (10 series)
- **Wages**: average hourly earnings, weekly hours

### Labor dynamics analysis

- Beveridge curve data (V/U ratio over time)
- Labour market flows (EU/UE rates)
- HP filter decomposition (trend/cycle)
- Rolling correlations

## What actually ships here

```
PortableDashboard/
├── Dashboard/                 # R Shiny application
│   ├── app.R                  # main application (frozen at v5.0)
│   ├── global.R               # configuration
│   ├── data_loader.R          # data loading (portable paths)
│   ├── geographic_module.R
│   ├── treasury_module.R      # verbatim copy of ../Dashboard/treasury_module.R
│   ├── inflation_module.R     # verbatim copy of ../Dashboard/inflation_module.R
│   ├── labor_dynamics_module.R  # verbatim copy of ../Dashboard/labor_dynamics_module.R
│   └── wages_hours_module.R   # verbatim copy of ../Dashboard/wages_hours_module.R
├── .here                      # marks the package root - do not delete
├── install_packages.R
├── launch_dashboard.bat
└── README.md                  # this file
```

Four of the modules are byte-identical copies of the maintained ones one level up.
That duplication is deliberate: it is what makes this folder self-contained. Edit
`../Dashboard/` and re-copy rather than diverging the two.

`Data/` and `Dashboard/www/data/` are git-ignored and therefore absent from a
clone; see "Data is NOT included" above.

## Data sources

- **FRED** (Federal Reserve Economic Data) — via the FRED API collector
- **BLS JOLTS** (Job Openings and Labor Turnover Survey)

## Technical notes

- Uses the **here** package for portable paths — works from any working directory
- Uses **data.table** for fast in-memory data manipulation
- Uses **echarts4r** for interactive JavaScript charts
- Data is pre-loaded at startup for performance
- The `.here` file marks the package root — do not delete it

## Snapshot history

- **v5.0** (2025-12-07): added Labor Dynamics & Wages tabs, JOLTS data — this snapshot
- **v4.0** (2025-11-28): full dashboard with 8 tabs
- **v3.0**: basic CPI/PCE analysis

## Troubleshooting

**"Package not found" errors:**

```r
source("install_packages.R")
```

**Data not loading:** you are almost certainly missing the `Data/` tree — see
"Data is NOT included" above. Also confirm you are running from `Dashboard/`.

**Charts not displaying:** update echarts4r — `install.packages("echarts4r")`

---
*Part of the Gordon / StarCruiser project*
*Data: public economic data sources*
