import hmac
from functools import wraps
from flask import Flask, render_template, request, redirect, flash, session
import json
import math
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-secret')
GROUP_PASSWORD = os.environ.get('GROUP_PASSWORD', 'Samiah')

def login_required(view):
    """Send visitors to the login page unless they are logged in."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to access this page.", "error")
            return redirect("/login")
        return view(*args, **kwargs)
    return wrapper

DATA_FILE = os.path.join(os.path.dirname(__file__), "Savings_data.json")


def load_members():
    """Read members from the json file, or return an empty list."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            saved_members = json.load(file)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return []

    if not isinstance(saved_members, list):
        return []

    members = []
    for member in saved_members:
        if not isinstance(member, dict):
            continue

        member_id = member.get("id")
        name = member.get("name")
        if member_id is None or name is None:
            continue

        try:
            contributions = float(member.get("contributions", 0.0))
            loan = float(member.get("loan", 0.0))
        except (TypeError, ValueError):
            continue

        if not math.isfinite(contributions) or not math.isfinite(loan):
            continue

        members.append({
            "id": str(member_id),
            "name": str(name),
            "contributions": contributions,
            "loan": loan,
        })
    return members


def save_members(members):
    """Write all members to the JSON file."""
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(members, file, indent=2)


@app.route("/")
@login_required
def home():
    """Show all members and the group total."""
    members = load_members()
    total = sum(m["contributions"] for m in members)
    return render_template("index.html", members=members, total=total)


@app.route("/add", methods=["POST"])
@login_required
def add():
    """Add a member from the form and tell the user what happened"""
    name = request.form.get("name", "").strip()
    member_id = request.form.get("member_id", "").strip()
    members = load_members()

    if not name or not member_id:
        flash("Name and ID can not be empty.", "error")
    elif any(m["id"] == member_id for m in members):
        flash(f"Member with ID {member_id} already exists.", "error")
    else:
        members.append({
            "id": member_id,
            "name": name,
            "contributions": 0.0,
            "loan": 0.0,
        })
        save_members(members)
        flash(f"Member added: {name}", "success")

    return redirect("/")


@app.route("/transaction", methods=["POST"])
@login_required
def transaction():
    """Record a contribution, loan or repayment with feedback."""
    member_id = request.form.get("id", "").strip()
    action = request.form.get("action", "")

    # Validate the amount: must be a number greater than 0
    try:
        amount = float(request.form.get("amount", ""))
    except (TypeError, ValueError):
        flash("Please enter a valid amount.", "error")
        return redirect("/")
    if not math.isfinite(amount) or amount <= 0:
        flash("Please enter an amount greater than 0.", "error")
        return redirect("/")

    members = load_members()
    for member in members:
        if member["id"] != member_id:
            continue

        if action == "contribution":
            member["contributions"] += amount
            flash(f"Recorded {amount:.2f} for {member['name']}.", "success")
        elif action == "loan":
            member["loan"] += amount
            flash(f"Loan of {amount:.2f} given to {member['name']}.", "success")
        elif action == "repay":
            if amount > member["loan"]:
                flash(f"Repayment amount exceeds loan for {member['name']}.", "error")
            else:
                member["loan"] -= amount
                flash(f"Repayment of {amount:.2f} recorded for {member['name']}.", "success")
                save_members(members)
        else:
            flash("Invalid transaction type.", "error")
            break

        if action in ("contribution", "loan"):
            save_members(members)
        break
    else:
        flash("Member not found.", "error")

    return redirect("/")

@app.route("/login", methods=["GET", "POST"])
def login():
    """show the login form and check the group password."""
    if request.method == "POST":
        password = request.form["password"]
        if hmac.compare_digest(password, GROUP_PASSWORD):
            session["logged_in"] = True
            flash("Logged in successfully.", "success")
            return redirect("/")
        else:
            flash("Incorrect password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    """Log the user out and redirect to the home page."""
    session.pop("logged_in", None)
    flash("Logged out successfully.", "success")
    return redirect("/")
    
if __name__ == "__main__":
    app.run(debug=True)

    
        
