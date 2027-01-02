# UniGreen – Smart Campus Recycling & Rewards System

UET Lahore · Software Engineering Lab (CMPE-311L) · Fizza Fatima, Charisma Angel, Irta Rehman

Students log their recycling with a photo, the Green Office verifies it, and students earn **Green Points** to spend on café coupons. Built with FastAPI, Jinja2 and MySQL.

## Run it

1. Create and turn on the virtual environment (first time only):
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. In MySQL Workbench, run `unigreen_mysql.sql` (creates the database and sample data).
   Already have the database? Run `migrations/add_department.sql` once instead.
3. Make a file called `.env` next to `main.py` (never upload it to GitHub):
   ```
   DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/unigreen
   ```
4. Start the website:
   ```
   uvicorn main:app --reload
   ```
   Open http://127.0.0.1:8000. Sample logins use the password `password123`
   (admin: `ali.raza@uet.edu.pk`, student: `charisma.angel@student.uet.edu.pk`).

## Put it online (Railway)

The project is ready for [Railway](https://railway.com): `railway.json` tells it how to start, and `seed.py` creates the tables and sample data the first time (it never wipes existing data).

1. Sign in to Railway with GitHub. **New Project → Deploy from GitHub repo** → choose this repo.
2. In the same project: **+ New → Database → MySQL**.
3. Open the web service → **Variables** and add:
   - `DATABASE_URL` = `${{MySQL.MYSQL_URL}}`
   - `SECRET_KEY` = any long random text
4. Web service → **Settings → Networking → Generate Domain**. That's your public link.
5. (Optional) To keep uploaded photos after a redeploy, add a **Volume** to the web service mounted at `/app/static/uploads`.

Every push to `main` redeploys the site automatically.

## Debug it (VS Code)

The debugger settings are in `.vscode/launch.json`, so they come with `git pull`.

1. Install the **Python Debugger** extension in VS Code.
2. Press `Ctrl+Shift+P` → **Python: Select Interpreter** → choose the one in `venv`.
3. Stop any `uvicorn` already running in a terminal.
4. Click in the margin left of a line number to set a red **breakpoint** (for example inside `redeem_submit` in `routers/rewards.py`).
5. Press **F5** and pick **UniGreen: FastAPI (debug)**. Open the website and do the action: VS Code stops on your breakpoint.
6. Use **F10** (next line), **F11** (step into), **F5** (continue), and look at the variables on the left.

Breakpoints also work inside the Jinja2 HTML templates.

## Who made what

| Part | Files | By |
| --- | --- | --- |
| Models, log recycling, history, guide, bins, bin reports, verify entries | `models.py`, `routers/recycling.py`, `routers/bins.py` | Fizza |
| Rewards, coupons, confirm coupons, leaderboard (students + departments), Figma theme, intro, brand guide, waste report | `routers/rewards.py`, `routers/reports.py`, `static/theme.css`, `docs/BRAND_GUIDE.md` | Charisma |
| Admin dashboard, manage users, Green Events, pickups, bin map | `routers/admin.py` | Irta |

## Team rules

- Always say "Green Points", never "coins". No QR codes anywhere.
- New pages extend `layout.html` and get a menu link.
- Work on your own branch and open a pull request into `main`.
