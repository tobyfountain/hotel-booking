from flask import Flask, redirect, render_template, request, session, flash, url_for
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from cs50 import SQL
from datetime import datetime, date
from functools import wraps
import python_weather
import asyncio

from helpers import login_required

# Configure application
app = Flask(__name__)
app.secret_key = 'test_secret_key' 

# Enable debug mode
app.config["DEBUG"] = True
app.config["ENV"] = "development"

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///hotel.db")

# Dictionary to show user friendly descriptions on reservations
SUITE_TYPE_MAPPING = {
    "Executive Suite": "executive",
    "Premier Suite": "premier",
    "tourist_tax": "Tourist Tax" 
}

async def get_weather(city):
    client = python_weather.Client()
    weather = await client.get(city)  # Use the get method instead of find
    await client.close()
    return weather


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        
        user_id = session.get("user_id")
        
        # Fetch the user's class from the database using positional parameters
        user = db.execute("SELECT user_class FROM users WHERE id = ?", user_id)
        
        if not user or user[0]['user_class'] != 'admin':
            flash("Invalid admin class.", "error")
            return redirect(url_for("index"))
        
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def index():
    # Get the weather data for Hong Kong
    weather_data = asyncio.run(get_weather("Hong Kong"))

    # Access the temperature directly from the Forecast object
    temperature = weather_data.temperature

    return render_template("index.html", passthrough=temperature)


@app.route("/account")
@login_required
def account():
    
    # Select reservations for current user from database. Save in dictionary. 
    rows = db.execute(
        """
        SELECT reservations.reservation_id,
               reservations.check_in_date,
               reservations.check_out_date,
               rooms.type
        FROM reservations
        JOIN rooms ON reservations.room_id = rooms.room_id
        WHERE reservations.user_id = ?
        ORDER BY reservations.check_in_date
        """,
        session["user_id"],
    )

    # Create a list to store reservation details
    reservations = []
    
    # Save todays date as a variable to allow checking if reservation can be cancelled
    today = date.today()
    
    # Reverse the mapping for lookup
    reverse_suite_type_mapping = {v: k for k, v in SUITE_TYPE_MAPPING.items()}

    # Loop through each row
    for row in rows:
        check_in_date = datetime.strptime(row["check_in_date"], "%Y-%m-%d").date()
        check_out_date = datetime.strptime(row["check_out_date"], "%Y-%m-%d").date()
        room_type_final = reverse_suite_type_mapping.get(row["type"], row["type"])

        # Append the reservation details to the list. Can_cancel is used to validate whether or not to display a cancel button
        reservations.append(
            {
                "id": row["reservation_id"],
                "check_in": check_in_date.strftime("%d %B %Y"),
                "check_out": check_out_date.strftime("%d %B %Y"),
                "room_type": room_type_final,
                "can_cancel": check_in_date > today,
            }
        )

    # Look up first name and surname
    name_dict = db.execute("SELECT first_name, surname FROM users WHERE id = ?", session["user_id"])
    first_name = name_dict[0]["first_name"]
    surname = name_dict[0]["surname"]

    # Pass the reservations list to the template
    return render_template(
        "account.html",
        first_name=first_name,
        surname=surname,
        reservations=reservations,
    )

@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/admin")
@admin_required
def admin():
    today = datetime.now().strftime('%Y-%m-%d')

    # Query for people checking in today
    query_check_in = """
    SELECT reservations.reservation_id, rooms.number, users.surname || ', ' || users.first_name AS guest_name, reservations.check_out_date
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    WHERE reservations.check_in_date = ?
    """
    check_in_today = db.execute(query_check_in, today)
    
    # Query for people checking out today
    query_check_out = """
    SELECT reservations.reservation_id, rooms.number, users.surname || ', ' || users.first_name AS guest_name, reservations.check_out_date
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    WHERE reservations.check_out_date = ?
    """
    check_out_today = db.execute(query_check_out, today)

    return render_template("backend_dashboard.html", check_in_today=check_in_today, check_out_today=check_out_today)


@app.route("/backend_customers")
@admin_required
def backend_customers():

    # Query for all customers
    query_guests = """
    SELECT surname ||', '|| first_name AS guest_name, username
    FROM users
    WHERE user_class = "customer"
    ORDER BY surname
    """
    guests = db.execute(query_guests)

    
    return render_template("backend_customers.html", guests=guests)



@app.route("/backend_billing_detail/<int:reservation_id>", methods=["GET", "POST"])
@admin_required
def backend_billing_detail(reservation_id):
    # Query to get reservation details including paid status
    query_reservation_details = """
    SELECT reservations.reservation_id, reservations.check_out_date, reservations.check_in_date, users.surname || ', ' || users.first_name AS guest_name, rooms.type, reservations.paid
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    WHERE reservations.reservation_id = ?
    """
    reservation = db.execute(query_reservation_details, reservation_id)[0]

    # Debugging print statement to verify the 'paid' status
    print(f"Paid status: {reservation['paid']}")

    # Calculate nights stayed using the datetime module
    check_in_date = datetime.strptime(reservation['check_in_date'], '%Y-%m-%d').date()
    check_out_date = datetime.strptime(reservation['check_out_date'], '%Y-%m-%d').date()
    nights = (check_out_date - check_in_date).days

    # Get the nightly rate and tourist tax
    nightly_rate = db.execute("SELECT price FROM prices WHERE type = ?", reservation['type'])[0]['price']
    tourist_tax = db.execute("SELECT price FROM prices WHERE type = 'tourist_tax'")[0]['price']

    # Calculate total price
    total_room_cost = nights * nightly_rate
    total_tourist_tax = nights * tourist_tax
    total_cost = total_room_cost + total_tourist_tax

    # Format the prices to 2 decimal places
    nightly_rate = f"{nightly_rate:.2f}"
    tourist_tax = f"{tourist_tax:.2f}"
    total_room_cost = f"{total_room_cost:.2f}"
    total_tourist_tax = f"{total_tourist_tax:.2f}"
    total_cost = f"{total_cost:.2f}"

    return render_template('backend_billing_detail.html', reservation=reservation, nights=nights, nightly_rate=nightly_rate, tourist_tax=tourist_tax, total_room_cost=total_room_cost, total_tourist_tax=total_tourist_tax, total_cost=total_cost)

@app.route("/backend_billing_initial")
@admin_required
def backend_billing_initial():

    # Query for all reservations
    query_reservations = """
    SELECT reservations.reservation_id, reservations.check_out_date, reservations.check_in_date, users.surname || ', ' || users.first_name AS guest_name
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    ORDER BY reservations.check_out_date
    """
    reservations = db.execute(query_reservations)

    return render_template("backend_billing_initial.html", reservations=reservations)


@app.route("/backend_occupancy")
@admin_required
def backend_occupancy():
    today = datetime.now().strftime('%Y-%m-%d')

    # Query for occupied rooms today
    query_occupied = """
    SELECT rooms.number, users.surname || ', ' || users.first_name AS guest_name, reservations.check_out_date
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    WHERE reservations.check_in_date <= ? AND reservations.check_out_date >= ?
    """
    occupied_rooms = db.execute(query_occupied, today, today)

    return render_template("backend_occupancy.html", rooms=occupied_rooms,)


@app.route("/backend_payments")
@admin_required
def backend_payments():
    query = """
    SELECT t.timestamp, u.first_name, u.surname, t.amount
    FROM transactions t
    JOIN users u ON t.user_id = u.id
    ORDER BY t.timestamp
    """
    transactions = db.execute(query)

    # Format the data for display
    formatted_transactions = [
        {
            'date': datetime.strptime(trans['timestamp'], '%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d'),
            'time': datetime.strptime(trans['timestamp'], '%Y-%m-%d %H:%M:%S').strftime('%H:%M:%S'),
            'guest_name': f"{trans['first_name'].title()} {trans['surname'].title()}",
            'amount': f"{trans['amount']:.2f}"
        }
        for trans in transactions
    ]

    return render_template('backend_payments.html', transactions=formatted_transactions)


@app.route("/backend_prices", methods=["GET", "POST"])
def backend_prices():
    if request.method == "POST":
        # Handle POST request to update prices
        for price_id in request.form:
            new_price = request.form[price_id]
            db.execute("UPDATE prices SET price = ? WHERE id = ?", new_price, price_id)

    # Retrieve current prices
    prices = db.execute("SELECT * FROM prices")

    # Format prices to 2 decimal places
    for price in prices:
        price['price'] = format(price['price'], '.2f')  # or use f"{price['price']:.2f}" for f-strings

    # Render the template with prices and SUITE_TYPE_MAPPING
    return render_template('backend_prices.html', prices=prices, SUITE_TYPE_MAPPING=SUITE_TYPE_MAPPING)


@app.route("/backend_reservations")
@admin_required
def backend_reservations():
    today = datetime.now().strftime('%Y-%m-%d')

    # Query for all future reservations
    query_reservations = """
    SELECT reservations.check_out_date, reservations.check_in_date, users.surname || ', ' || users.first_name AS guest_name, rooms.number
    FROM reservations
    JOIN rooms ON reservations.room_id = rooms.room_id
    JOIN users ON reservations.user_id = users.id
    WHERE reservations.check_in_date >= ?
    ORDER BY reservations.check_in_date
    """
    reservations = db.execute(query_reservations, today)

    
    return render_template("backend_reservations.html", rooms=reservations)


@app.route("/cancel/<int:reservation_id>", methods=["POST"])
@login_required
def cancel_reservation(reservation_id):
    
    # Check if the reservation belongs to the current user
    reservation = db.execute(
        "SELECT * FROM reservations WHERE reservation_id = ? AND user_id = ?",
        reservation_id,
        session["user_id"],
    )

    # Error message flashed to user if no reservation found when they try to cancel
    if not reservation:
        flash("Reservation not found or unauthorized", "danger")
        return redirect(url_for("account"))

    # Logic to check that reservation check in date is in the future
    try:
        check_in_date = datetime.strptime(
            reservation[0]["check_in_date"], "%Y-%m-%d"
        ).date()
    # Error handling - flash warning to user
    except (TypeError, ValueError):
        flash("Reservation not found or unauthorized", "danger")
        return redirect(url_for("account"))

    # Prevent user from cancelling past reservations
    if check_in_date <= date.today():
        flash("Past reservations cannot be cancelled", "danger")
        return redirect(url_for("account"))

    # Delete valid (future) reservation from the database
    db.execute("DELETE FROM reservations WHERE reservation_id = ?", reservation_id)
    flash("Reservation cancelled successfully", "success")
    return redirect(url_for("account"))


@app.route("/credits")
def credits():
    return render_template("credits.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    
    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Ensure username was submitted
        if not request.form.get("username"):
            flash("Email not input", "error")
            return redirect(url_for("login"))

        # Ensure password was submitted
        elif not request.form.get("password"):
            flash("Password not input", "error")
            return redirect(url_for("login"))

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            flash("Invalid email or password", "error")
            return redirect(url_for("login"))

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        flash("Log in success. Welcome to your account.", "success")
        return redirect(url_for("account"))

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/login_admin", methods=["GET", "POST"])
def login_admin():
    
    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Ensure username was submitted
        if not request.form.get("username"):
            flash("Username not input", "error")
            return redirect(url_for("login_admin"))

        # Ensure password was submitted
        elif not request.form.get("password"):
            flash("Password not input", "error")
            return redirect(url_for("login_admin"))

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            flash("Invalid username or password", "error")
            return redirect(url_for("login_admin"))
        
        # Check user is an admin user
        user_class = rows[0]["user_class"]
        if user_class != "admin":
            flash("Invalid admin class.", "error")
            return redirect(url_for("index"))

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        flash("Log in success.", "success")
        return redirect(url_for("admin"))

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login_admin.html")


@app.route("/logout")
def logout():

    # Forget any user_id
    session.clear()

    # Redirect user to index
    flash("Logged out.", "success")
    return redirect("/")

@app.route("/register", methods=["GET", "POST"])
def register():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

       # Ensure username was submitted
        if not request.form.get("username"):
            flash("Email not provided", "error")
            return redirect(url_for("register"))

        # Ensure password was submitted
        elif not request.form.get("password"):
            flash("Password not provided", "error")
            return redirect(url_for("register"))

        # Ensure password and confirmation match
        elif request.form.get("password") != request.form.get("confirmation"):
            flash("Passwords did not match", "error")
            return redirect(url_for("register"))

        # Ensure first name was submitted
        elif not request.form.get("first_name"):
            flash("First name not provided", "error")
            return redirect(url_for("register"))

        # Ensure password and confirmation match
        elif not request.form.get("surname"):
            flash("Surname not provided", "error")
            return redirect(url_for("register"))

        # Try to insert username into database. Check if already taken.
        try:
            username = request.form.get("username")
            password_hash = generate_password_hash(request.form.get("password"))
            first_name = request.form.get("first_name")
            surname = request.form.get("surname")
            db.execute("INSERT INTO users (username, hash, user_class, surname, first_name) VALUES (?, ?, ?, ?, ?)", username, password_hash, "customer", surname, first_name)
        except ValueError:
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

    # Redirect user to login page
        flash("Registration success. Please log in to view your account.", "error")
        return redirect(url_for("login"))

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("register.html")


@app.route("/reservation", methods=["GET", "POST"])
@login_required
def reservation():
    if request.method == "POST":

        # Get form data and save as variables
        print("saving variables")
        check_in = request.form.get("checkIn")
        check_out = request.form.get("checkOut")
        suite_type_display = request.form.get("suiteType")

        # Map user-friendly suite type to database value
        suite_type = SUITE_TYPE_MAPPING.get(suite_type_display)
        if not suite_type:
            flash("Invalid suite type selected.", "error")
            return render_template('reservation.html')

        # Check availability of selected type of room
        rooms_available = db.execute(
            """
            SELECT COUNT(room_id) FROM rooms 
            WHERE type = ? 
            AND room_id NOT IN (
                SELECT room_id FROM reservations 
                WHERE ? < check_out_date AND ? > check_in_date
            )
            """, suite_type, check_in, check_out)
        
        rooms_available_count = rooms_available[0]['COUNT(room_id)']
        print(f"Rooms available: {rooms_available_count}")
        if rooms_available_count < 1:
            flash("Your selected suite is unavailable for the dates selected.", "error")
            return render_template('reservation.html')

        # Identify room to be reserved
        reserved_room_dict = db.execute(
            """
            SELECT room_id FROM rooms 
            WHERE type = ? 
            AND room_id NOT IN (
                SELECT room_id FROM reservations 
                WHERE ? < check_out_date AND ? > check_in_date
            )
            """, suite_type, check_in, check_out)
        
        print(reserved_room_dict)
        reserved_room = reserved_room_dict[0]["room_id"]
        print(f"Reserved room: {reserved_room}")

        # Calculate price of stay
        nights = (datetime.strptime(check_out, "%Y-%m-%d") - datetime.strptime(check_in, "%Y-%m-%d")).days
        print(f"Nights: {nights}")

        nightly_rate_dict = db.execute("SELECT price FROM prices WHERE type = ?", suite_type)
        tourist_tax_rate_dict = db.execute("SELECT price FROM prices WHERE type = ?", "tourist_tax")
        nightly_rate = nightly_rate_dict[0]["price"]
        tourist_tax_rate = tourist_tax_rate_dict[0]["price"]

        room_total = round(nightly_rate * nights, 2)
        tourist_tax_total = round(tourist_tax_rate * nights, 2)
        stay_total = round(room_total + tourist_tax_total, 2)

        print(f"Nightly rate: {nightly_rate}")
        print(f"Tourist tax rate: {tourist_tax_rate}")
        print(f"Room total: {room_total}")
        print(f"Tourist tax total: {tourist_tax_total}")
        print(f"Stay total: {stay_total}")

        session["reservation_request"] = {"check_in": check_in, "check_out": check_out, "room_id": reserved_room}
        print(session)
        return render_template("reservation_confirm.html", 
                               check_in_date=check_in, 
                               check_out_date=check_out, 
                               suite_selected=suite_type_display, 
                               nightly_rate=f"{nightly_rate:.2f}", 
                               tourist_tax_rate=f"{tourist_tax_rate:.2f}", 
                               suite_total=f"{room_total:.2f}", 
                               tourist_tax_total=f"{tourist_tax_total:.2f}", 
                               stay_total=f"{stay_total:.2f}")

    return render_template("reservation.html")



@app.route("/reservation_confirm", methods=["GET", "POST"])
@login_required
def reservation_confirm():
    if request.method == "POST":
        # Retreive session data
        reservation_data = session.get("reservation_request", {})

        # Assign session data to local variables
        check_in = reservation_data.get('check_in', 'N/A')
        check_out = reservation_data.get('check_out', 'N/A')
        reserved_room = reservation_data.get('room_id', 'N/A')
        user_id = session["user_id"]
    
        # Insert reservation into database
        db.execute("INSERT INTO reservations (user_id, room_id, check_in_date, check_out_date) VALUES (?, ?, ?, ?)", user_id, reserved_room, check_in, check_out)

        # Inform user and redirect
        flash("Reservation successful.", "success")
        return redirect(url_for("account"))


@app.route("/mark_as_paid/<int:reservation_id>", methods=["POST"])
@admin_required
def mark_as_paid(reservation_id):
    user_id = db.execute("SELECT user_id FROM reservations WHERE reservation_id = ?", reservation_id)[0]['user_id']
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    amount = request.form['total_cost']
    
    # Insert the transaction into the transactions table
    db.execute("INSERT INTO transactions (user_id, timestamp, amount) VALUES (?, ?, ?)", user_id, timestamp, amount)
    
    # Update the reservation to mark it as paid
    db.execute("UPDATE reservations SET paid = 'yes' WHERE reservation_id = ?", reservation_id)
    
    flash("Transaction completed", "success")
    return redirect(url_for("backend_payments"))


@app.route("/reservation_login")
def reservation_login():
    return render_template("reservation_login.html")


@app.route("/rooms")
def rooms():
    return render_template("rooms.html")

# Ensure flask is running in debug mode (restart each time code changes)
if __name__ == '__main__':
    app.run(debug=True)
