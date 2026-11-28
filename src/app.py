import json
import os
from flask import Flask, render_template, request, redirect

app = Flask(__name__)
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
    """Add a member from the form, ignoring empty or duplicate IDs."""
    name = request.form["name"].strip()
    member_id = request.form["member_id"].strip()
    members = load_members()

    if name and member_id and all(m["id"] != member_id for m in members):
        members.append({
            "id": member_id,
            "name": name,
            "contributions": 0.0,
            "loan": 0.0,
        })
        save_members(members)
    return redirect("/")


@app.route("/transaction", methods=["POST"])
def transaction():
    """Record a contribution, loan or repayment for one member."""
    member_id = request.form.get("id", "").strip()
    action = request.form.get("action", "")

    # Validate the amount: must be a number greater than 0
    try:
        amount = float(request.form.get("amount", ""))
    except ValueError:
        return redirect("/")
    if amount <= 0:
        return redirect("/")

    members = load_members()
    for member in members:
        if member["id"] == member_id:
            if action == "contribution":
                member["contributions"] += amount
            elif action == "loan":
                member["loan"] += amount
            elif action == "repay" and amount <= member["loan"]:
                member["loan"] -= amount
            else:
                return redirect("/")
            save_members(members)
            break
    return redirect("/")
    
if __name__ == "__main__":
    app.run(debug=True)

    
        
