from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
import hashlib
import os
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24)

#  DB CONFIG 
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",   # change 
    "database": "vote_bank_db"
}

#  HELPERS

def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    return conn

def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated

#  ROUTES – AUTH

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = hash_password(request.form["password"])
        try:
            conn = get_db()
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT * FROM users WHERE username = %s AND password_hash = %s",
                (username, password)
            )
            user = cur.fetchone()
            conn.close()
            if user:
                if user["is_active"] == 0:
                    flash("Your account is deactivated.", "danger")
                    return redirect(url_for("login"))
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                session["voter_id"] = user["voter_id"]
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid credentials.", "danger")
        except Error as e:
            flash(f"Database error: {e}", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username   = request.form["username"].strip()
        password   = hash_password(request.form["password"])
        voter_id   = request.form["voter_id"].strip().upper()
        full_name  = request.form["full_name"].strip()
        age        = int(request.form["age"])
        constituency = request.form["constituency"].strip()

        if age < 18:
            flash("You must be at least 18 years old to register.", "danger")
            return redirect(url_for("register"))

        try:
            conn = get_db()
            cur  = conn.cursor()
            # Check duplicate voter_id
            cur.execute("SELECT id FROM users WHERE voter_id = %s OR username = %s", (voter_id, username))
            if cur.fetchone():
                flash("Voter ID or username already exists.", "danger")
                conn.close()
                return redirect(url_for("register"))

            cur.execute(
                """INSERT INTO users (username, password_hash, voter_id, full_name, age, constituency, role, is_active)
                   VALUES (%s, %s, %s, %s, %s, %s, 'voter', 1)""",
                (username, password, voter_id, full_name, age, constituency)
            )
            conn.commit()
            conn.close()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except Error as e:
            flash(f"Error: {e}", "danger")
    return render_template("register.html")

#  ROUTES – DASHBOARD

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    cur  = conn.cursor(dictionary=True)

    # Stats
    cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role='voter' AND is_active=1")
    total_voters = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM votes")
    total_votes = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM candidates WHERE is_active=1")
    total_candidates = cur.fetchone()["cnt"]

    # Active elections
    cur.execute("SELECT * FROM elections WHERE status='active'")
    active_elections = cur.fetchall()

    # Has this voter already voted (for any active election)?
    voted_elections = []
    if session["role"] == "voter":
        for el in active_elections:
            cur.execute(
                "SELECT id FROM votes WHERE voter_id=%s AND election_id=%s",
                (session["voter_id"], el["id"])
            )
            if cur.fetchone():
                voted_elections.append(el["id"])

    conn.close()
    return render_template("dashboard.html",
                           total_voters=total_voters,
                           total_votes=total_votes,
                           total_candidates=total_candidates,
                           active_elections=active_elections,
                           voted_elections=voted_elections)

#  ROUTES – VOTING

@app.route("/vote/<int:election_id>", methods=["GET", "POST"])
@login_required
def vote(election_id):
    if session["role"] != "voter":
        flash("Only voters can cast votes.", "warning")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cur  = conn.cursor(dictionary=True)

    # Verify election is active
    cur.execute("SELECT * FROM elections WHERE id=%s AND status='active'", (election_id,))
    election = cur.fetchone()
    if not election:
        flash("Election not found or not active.", "danger")
        conn.close()
        return redirect(url_for("dashboard"))

    # Already voted?
    cur.execute("SELECT id FROM votes WHERE voter_id=%s AND election_id=%s",
                (session["voter_id"], election_id))
    if cur.fetchone():
        flash("You have already voted in this election.", "warning")
        conn.close()
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        candidate_id = request.form.get("candidate_id")
        if not candidate_id:
            flash("Please select a candidate.", "danger")
        else:
            try:
                # Transaction-safe vote insertion
                conn.start_transaction()
                cur.execute(
                    "INSERT INTO votes (voter_id, election_id, candidate_id, voted_at) VALUES (%s,%s,%s,%s)",
                    (session["voter_id"], election_id, candidate_id, datetime.now())
                )
                cur.execute(
                    "UPDATE candidates SET vote_count = vote_count + 1 WHERE id = %s",
                    (candidate_id,)
                )
                conn.commit()
                flash("✅ Vote cast successfully!", "success")
                conn.close()
                return redirect(url_for("results", election_id=election_id))
            except Error as e:
                conn.rollback()
                flash(f"Transaction failed: {e}", "danger")

    cur.execute(
        "SELECT * FROM candidates WHERE election_id=%s AND is_active=1",
        (election_id,)
    )
    candidates = cur.fetchall()
    conn.close()
    return render_template("vote.html", election=election, candidates=candidates)

#  ROUTES – RESULTS

@app.route("/results/<int:election_id>")
@login_required
def results(election_id):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM elections WHERE id=%s", (election_id,))
    election = cur.fetchone()
    if not election:
        flash("Election not found.", "danger")
        conn.close()
        return redirect(url_for("dashboard"))

    cur.execute(
        "SELECT * FROM candidates WHERE election_id=%s ORDER BY vote_count DESC",
        (election_id,)
    )
    candidates = cur.fetchall()
    total = sum(c["vote_count"] for c in candidates) or 1

    conn.close()
    return render_template("results.html", election=election, candidates=candidates, total=total)

#  ROUTES – ADMIN

@app.route("/admin")
@login_required
@admin_required
def admin():
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM elections ORDER BY created_at DESC")
    elections = cur.fetchall()
    cur.execute("SELECT * FROM users WHERE role='voter' ORDER BY full_name")
    voters = cur.fetchall()
    cur.execute("SELECT c.*, e.title AS election_title FROM candidates c JOIN elections e ON c.election_id=e.id ORDER BY e.title, c.name")
    candidates = cur.fetchall()
    conn.close()
    return render_template("admin.html", elections=elections, voters=voters, candidates=candidates)

@app.route("/admin/election/add", methods=["POST"])
@login_required
@admin_required
def add_election():
    title       = request.form["title"].strip()
    description = request.form["description"].strip()
    start_date  = request.form["start_date"]
    end_date    = request.form["end_date"]
    try:
        conn = get_db()
        cur  = conn.cursor()
        cur.execute(
            "INSERT INTO elections (title, description, start_date, end_date, status, created_at) VALUES (%s,%s,%s,%s,'active',%s)",
            (title, description, start_date, end_date, datetime.now())
        )
        conn.commit()
        conn.close()
        flash("Election created.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("admin"))

@app.route("/admin/election/toggle/<int:election_id>")
@login_required
@admin_required
def toggle_election(election_id):
    try:
        conn = get_db()
        cur  = conn.cursor(dictionary=True)
        cur.execute("SELECT status FROM elections WHERE id=%s", (election_id,))
        el = cur.fetchone()
        new_status = "closed" if el["status"] == "active" else "active"
        cur.execute("UPDATE elections SET status=%s WHERE id=%s", (new_status, election_id))
        conn.commit()
        conn.close()
        flash(f"Election {'closed' if new_status=='closed' else 're-opened'}.", "info")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("admin"))

@app.route("/admin/candidate/add", methods=["POST"])
@login_required
@admin_required
def add_candidate():
    name        = request.form["name"].strip()
    party       = request.form["party"].strip()
    election_id = request.form["election_id"]
    try:
        conn = get_db()
        cur  = conn.cursor()
        cur.execute(
            "INSERT INTO candidates (name, party, election_id, vote_count, is_active) VALUES (%s,%s,%s,0,1)",
            (name, party, election_id)
        )
        conn.commit()
        conn.close()
        flash("Candidate added.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("admin"))

@app.route("/admin/voter/toggle/<int:user_id>")
@login_required
@admin_required
def toggle_voter(user_id):
    try:
        conn = get_db()
        cur  = conn.cursor(dictionary=True)
        cur.execute("SELECT is_active FROM users WHERE id=%s", (user_id,))
        u = cur.fetchone()
        new_status = 0 if u["is_active"] == 1 else 1
        cur.execute("UPDATE users SET is_active=%s WHERE id=%s", (new_status, user_id))
        conn.commit()
        conn.close()
        flash("Voter status updated.", "info")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("admin"))

#  API – live result data (JSON)

@app.route("/api/results/<int:election_id>")
@login_required
def api_results(election_id):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT name, party, vote_count FROM candidates WHERE election_id=%s ORDER BY vote_count DESC",
        (election_id,)
    )
    data = cur.fetchall()
    conn.close()
    return jsonify(data)

if __name__ == "__main__":
    app.run(debug=True)
