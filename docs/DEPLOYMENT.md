# Free Online Deployment Guide (Student Project)

Checked against current Posit publishing guidance (late 2026).

## Recommended option: Posit Connect Cloud (free)

**Why:** Easiest suitable free host for a student Shiny app. Free plan includes up to **5 apps**, stronger compute than the old shinyapps.io free tier, and public sharing for presentations.

| Item | Connect Cloud Free |
|---|---|
| Shiny apps | Up to 5 |
| Documents | Unlimited |
| Public link | Yes |
| Deploy from | GitHub, RStudio / Posit Publisher, `rsconnect` |
| Notes | shinyapps.io is migrating to Connect Cloud (auto waves start 2027) |

Website: https://connect.posit.cloud/

### What you must do (account steps I cannot do for you)

1. Create a free account at [Posit Connect Cloud](https://connect.posit.cloud/).
2. Prefer linking a **GitHub** account (easiest for this project).
3. Push this project to a GitHub repository (private is fine if Connect Cloud can access it), **or** deploy from RStudio with your Connect Cloud credentials.
4. Tell me when your account is ready if you want help with the final deploy command.

### Deploy from GitHub (recommended)

1. Push the `Financial_Analytics_Assignment` folder to GitHub.
2. In Connect Cloud → **Publish** → choose the repo.
3. Set the app directory to `app/` (contains `app.R`, `ui.R`, `server.R`, `global.R`).
4. Ensure project data under `data/` is included in the repo.
5. Publish and copy the public URL for your viva/presentation.

### Deploy from R (rsconnect) — after you log in

```r
# In R / RStudio, from the project root:
install.packages("rsconnect")
# Follow Connect Cloud / shinyapps login instructions in the IDE,
# then:
rsconnect::deployApp(
  appDir = "app",
  appFiles = NULL,  # or explicitly include ../data and ../R as needed
  appName = "financial-analytics-investor-dashboard"
)
```

**Important path note:** The app loads `../R` and `../data` relative to `app/`. For cloud deploy, either:

- Deploy the **whole project** and set the primary file to `app/app.R`, or
- Adjust `global.R` so `PROJECT_ROOT` points at the bundled root.

This project’s `global.R` already treats the parent of `app/` as the project root, so deploying the **entire project folder** with application directory `app` is the intended approach.

---

## Alternative: shinyapps.io (still usable, migrating)

- Free tier historically: up to 5 apps, limited hours/active time.
- Posit is consolidating into Connect Cloud; free shinyapps.io accounts are scheduled for migration waves in **2027**.
- Still workable for a near-term assignment if you already have an account: https://www.shinyapps.io/

```r
install.packages("rsconnect")
rsconnect::setAccountInfo(name = "<account>", token = "<token>", secret = "<secret>")
# Get token/secret from shinyapps.io dashboard after login — do not share them.
rsconnect::deployApp("app")
```

---

## Other options (usually harder for beginners)

| Option | Notes |
|---|---|
| Shinylive + GitHub Pages | Runs in browser via WebAssembly; advanced packaging; some packages may not work |
| Fly.io / Docker | More flexible; requires Dockerfile and cloud CLI |
| University Posit Connect | Ask SBUP if an institutional server exists |

---

## What I will not do without your permission

- Create accounts in your name
- Use your GitHub / Posit credentials or API tokens
- Publish privately owned data to a public URL without your OK

Once you create the account (and optionally a GitHub repo), say **“help me deploy”** and I will walk through the exact clicks/commands with you.
