# Local Setup & Run Guide

## Prerequisites
- Python 3.10 or newer
- `pip` for Python package management
- SQLite 3 (comes preinstalled on macOS and most Linux distributions)
- macOS only: WeasyPrint requires native libraries. Install once with `brew install cairo pango gdk-pixbuf libffi` (or the equivalent packages on Linux). On Windows, use the [official WeasyPrint binaries](https://weasyprint.readthedocs.io/en/stable/install.html).

## 1. Clone The Repository
```bash
git clone https://github.com/tobyfountain/hotel-booking.git
cd hotel-booking
```

## 2. Create & Activate A Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate            # macOS/Linux
.venv\Scripts\activate               # Windows PowerShell
```

## 3. Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

> Tip: If WeasyPrint or python-weather fails to build, confirm the native prerequisites from step 0 are installed and retry the `pip install` command.

## 4. Configure Environment Variables
The project ships with `.flaskenv`, which sets the defaults:
```
FLASK_APP=app.py
FLASK_ENV=development
```

If you prefer to set them manually for one shell session:
```bash
export FLASK_APP=app.py
export FLASK_ENV=development
```
On Windows PowerShell use:
```powershell
$env:FLASK_APP="app.py"
$env:FLASK_ENV="development"
```

## 5. Database Setup
- `hotel.db` (SQLite) is pre-populated with demo rooms, prices, users, reservations, and transactions.
- To start fresh, delete `hotel.db` and copy in your own schema/data, or use the existing tables and clear rows with SQLite.
- Need your own admin account? Use the registration form to create a customer user, then promote it in SQLite:
  ```bash
  sqlite3 hotel.db "UPDATE users SET user_class='admin' WHERE username='you@example.com';"
  ```

## 6. Launch The Development Server
```bash
flask run
```

- Visit `http://127.0.0.1:5000/` for the public site.
- Access the admin dashboard at `http://127.0.0.1:5000/admin` (requires an admin session as noted above).
- Live weather on the landing page is fetched via `python_weather`; ensure you have network access.

## 7. Optional: Running With Reloading Explicitly
Flask already runs in debug mode (auto-reload) thanks to `FLASK_ENV=development`. To disable reloading for production-style tests, run:
```bash
flask run --no-reload
```

## 8. Shutting Down
Press `Ctrl+C` in the terminal to stop the development server. Deactivate the virtual environment with `deactivate`.

---

Happy hacking! Let me know if you run into setup issues or need instructions for deploying the app. 
