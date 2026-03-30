# 🗳 Vote Bank Management System
### Stack: Python (Flask) · MySQL · HTML/CSS/JS

---

## Features
- **Role-based access** — Admin and Voter roles with separate capabilities
- **Transaction-safe voting** — MySQL transactions ensure no double-votes or corrupt counts
- **Encrypted passwords** — SHA-256 hashing (no plaintext storage)
- **Admin panel** — Create elections, add candidates, enable/disable voters
- **Live results** — Auto-refreshing results page with visual bar charts
- **Age validation** — Must be 18+ to register

---

## Setup (3 steps)

### 1. Database
```bash
mysql -u root -p < schema.sql
```

### 2. Configure DB password
Open `app.py` and change line:
```python
"password": "your_password",
```

### 3. Install & Run
```bash
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000

---

## Project Structure
```
vote_bank/
├── app.py              # Flask app (routes, DB logic, auth)
├── schema.sql          # MySQL schema + seed data
├── requirements.txt
├── templates/
│   ├── base.html       # Nav, flash messages
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── vote.html
│   ├── results.html
│   └── admin.html
└── static/
    ├── css/style.css
    └── js/main.js
```

---

## Key Implementation Details

### Transaction-safe vote (app.py)
```python
conn.start_transaction()
cur.execute("INSERT INTO votes ...")      # record vote
cur.execute("UPDATE candidates SET vote_count = vote_count + 1 ...")
conn.commit()   # atomic commit
# conn.rollback() on failure
```

### Role-based access (decorators)
```python
@login_required   # blocks unauthenticated users
@admin_required   # blocks non-admins
```

### One-vote-per-election enforcement
MySQL `UNIQUE KEY (voter_id, election_id)` at DB level + Python check.
