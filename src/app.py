import json
import os
from flask import Flask, render_template, request, redirect, flash

app = Flask(__name__)
app.secret_key = "change-this-to-any-random-text"
DATA_FILE = os.path.join(os.path.dirname(__file__), "Savings_data.json")


def load_members():
    """Read members from the json file, or return an empty list."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE) as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


def save_members(members):
    """Write all members to the JSON file."""
    with open(DATA_FILE, "w") as file:
        json.dump(members, file, indent=2)


@app.route("/")
def home():
    """Show all members and the group total."""
    members = load_members()
    total = sum(m["contributions"] for m in members)
    return render_template("index.html", members=members, total=total)


@app.route("/add", methods=["POST"])
def add():
    """Add a member from the form and tell the user what happened"""
    name = request.form["name"].strip()
    member_id = request.form["member_id"].strip()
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
def transaction():
    """Record a contribution, loan or repayment with feedback."""
    member_id = request.form["id"]
    action = request.form["action"]

    # Validate the amount: must be a number greater than 0
    try:
        amount = float(request.form["amount"])
    except ValueError:
        flash("Please enter a valid amount.", "error")
        return redirect("/")
    if amount <= 0:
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
    
if __name__ == "__main__":
    app.run(debug=True)

    
        
