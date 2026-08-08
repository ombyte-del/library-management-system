"""Flask web interface for the Library Inventory application."""
import os
from datetime import date

import mysql.connector
from flask import Flask, flash, redirect, render_template_string, request, url_for

from librarian_functionality1 import Librarian

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "change-this-secret-key")
library = Librarian()




@app.route("/")
def index():
    try:
        # Fetch data from database
        books = library.book_data()
        members = library.member_data()
        loans = library.active_loan()

        # Send data to HTML template
        return render_template_string(
            PAGE_TEMPLATE,
            books=books,
            members=members,
            loans=loans
        )

    except mysql.connector.Error as error:
        # Show error message on webpage
        flash(f"Database error: {error}", "error")

        # Render page with empty data so app does not crash
        return render_template_string(
            PAGE_TEMPLATE,
            books=[],
            members=[],
            loans=[]
        )


@app.route("/add_book", methods=["POST"])
def add_book():
    try:
      shelf=request.form["shelf"].strip()
      book_name = request.form["book_name"].strip()
      author = request.form["author"]
      year_of_publication=request.form["year_of_publication"]
      number_of_copies=request.form["number_of_copies"]

      library.add_new_book(shelf, book_name, author, year_of_publication, number_of_copies)

      flash("Book added.", "success")
    except Exception as error:
        flash(f"Could not add book: {error}", "error")

    return redirect(url_for("index"))


@app.route("/add_member",methods=["POST"])

def add_member():
    try:
        member_code = request.form["member_code"].strip()
        member_name = request.form["member_name"].strip()
        email=request.form["email"].strip()
        phone=request.form["phone"].strip()
        library.add_new_member(member_code, member_name, email, phone)

        flash("Member added.", "success")
    except Exception as error:
        flash(f"Could not add member: {error}", "error")
    return redirect(url_for("index"))



@app.route("/issue_book",methods=["POST"])
def issue_book():
     try:
        book_id=request.form.get("book_id", type=int)
        member_id=request.form.get("member_id", type=int)
        notes=request.form.get("notes", "")
        due_text=request.form.get("due_on", "")

        if due_text:
            due_on=date.fromisoformat(due_text) if due_text else None
        else:
            due_on=None

        loan_id=library.issue_book(book_id, member_id, due_on, notes)

        flash("book is issued successful")

     except Exception as error:
         flash("could not issue book")
     return redirect(url_for("index"))















@app.post("/return")
def return_book():
    try:
        fine = library.submit_back_book(request.form.get("loan_id", type=int))
        flash(f"Book returned successfully. Fine: {fine:.2f}", "success")
    except Exception as error:
        flash(f"Could not return book: {error}", "error")
    return redirect(url_for("index"))


@app.post("/members/<int:member_id>/deactivate")
def remove_member(member_id):
    try:
        library.remove_member(member_id)
        flash("Member deactivated.", "success")
    except Exception as error:
        flash(f"Could not deactivate member: {error}", "error")
    return redirect(url_for("index"))
# flask root for remove_book function
@app.route("/remove_book",methods=["POST"])
def remove_book():
    book_id=request.form.get("book_id", type=int)

    if not book_id:
        return "book is not find"

    success=library.remove_booK(book_id)
    if success:
        return redirect(url_for("index"))
    else:
        return "book not found"




PAGE_TEMPLATE = """
<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OM LIBRARY</title><style>
body{background:#f4f7fb;color:#1f2937;font-family:Arial;margin:0}main{max-width:1180px;margin:auto;padding:28px 18px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px}.card{background:white;border-radius:10px;box-shadow:0 2px 8px #dce3ee;padding:18px}label{display:block;font-weight:bold;margin:10px 0 4px}input,textarea{box-sizing:border-box;border:1px solid #cbd5e1;border-radius:5px;padding:9px;width:100%}button{background:#1d4ed8;border:0;border-radius:5px;color:white;cursor:pointer;margin-top:14px;padding:10px 13px}.danger{background:#b91c1c;margin:0}table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #e2e8f0;padding:10px;text-align:left}.table-card{margin-top:20px;overflow-x:auto}.success,.error{border-radius:5px;padding:11px}.success{background:#dcfce7;color:#166534}.error{background:#fee2e2;color:#991b1b}</style></head><body><main>
<h1>OM LIBRARY</h1><p>Manage books, members, and loans.</p>{% for category,message in get_flashed_messages(with_categories=true) %}<p class="{{ category }}">{{ message }}</p>{% endfor %}
<section class="grid"><form class="card" method="post" action="{{ url_for('add_book') }}"><h2>Add book</h2><label>Shelf</label><input name="shelf" placeholder="A-01" required><label>Title</label><input name="book_name" required><label>Author</label><input name="author" required><label>Year</label><input type="number" name="year_of_publication" min="0"><label>Copies</label><input type="number" name="number_of_copies" min="1" required><button>Add book</button></form>
<form class="card" method="post" action="{{ url_for('add_member') }}"><h2>Register member</h2><label>Member code</label><input name="member_code" required><label>Name</label><input name="member_name" required><label>Email</label><input type="email" name="email"><label>Phone</label><input name="phone"><button>Register</button></form>
<form class="card" method="post" action="{{ url_for('issue_book') }}"><h2>Issue book</h2><label>Member ID</label><input type="number" name="member_id" required><label>Book ID</label><input type="number" name="book_id" required><label>Due date</label><input type="date" name="due_on"><label>Notes</label><textarea name="notes"></textarea><button>Issue book</button></form>
<form class="card" method="post" action="{{ url_for('return_book') }}"><h2>Return book</h2><label>Loan ID</label><input type="number" name="loan_id" required><button>Return book</button></form></section>
<section class="card table-card"><h2>Books</h2><table><tr><th>ID</th><th>Shelf</th><th>Title</th><th>Author</th><th>Year</th><th>Copies</th><th>Status</th></tr>{% for book in books %}<tr><td>{{ book.book_id }}</td><td>{{ book.shelf }}</td><td>{{ book.book_name }}</td><td>{{ book.author }}</td><td>{{ book.year_of_publication or '-' }}</td><td>{{ book.available_copies }}/{{ book.number_of_copies }}</td><td>{{ book.status }}</td></tr>{% else %}<tr><td colspan="7">No books found.</td></tr>{% endfor %}</table></section>
<section class="card table-card"><h2>Active loans</h2><table><tr><th>Loan ID</th><th>Book</th><th>Member</th><th>Issued</th><th>Due</th></tr>{% for loan in loans %}<tr><td>{{ loan.loan_id }}</td><td>{{ loan.book_name }}</td><td>{{ loan.member_name }}</td><td>{{ loan.issued_on }}</td><td>{{ loan.due_on }}</td></tr>{% else %}<tr><td colspan="5">No active loans.</td></tr>{% endfor %}</table></section>
<section class="card table-card"><h2>Members</h2><table><tr><th>ID</th><th>Code</th><th>Name</th><th>Email</th><th>Status</th><th>Action</th></tr>{% for member in members %}<tr><td>{{ member.member_id }}</td><td>{{ member.member_code }}</td><td>{{ member.member_name }}</td><td>{{ member.email or '-' }}</td><td>{{ 'Active' if member.active else 'Inactive' }}</td><td>{% if member.active %}<form method="post" action="{{ url_for('remove_member', member_id=member.member_id) }}"><button class="danger">Deactivate</button></form>{% endif %}</td></tr>{% else %}<tr><td colspan="6">No members found.</td></tr>{% endfor %}</table></section></main></body></html>
<h3>Remove Book</h3>
<form action="/remove_book" method="post">
  <input type="number" name="book_id" placeholder="Enter Book Id" required>
  <button type="submit">Remove Book</button>
</form>"""


if __name__ == "__main__":
    app.run(debug=True)
