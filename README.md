# BookNest

BookNest is a local booking website for barber appointments, hotel stays and function halls. It includes the React source and browser bundle, Django backend, Django admin interface, MySQL migrations, tests and nine sample listings.

## Project files


| Path | Contents |
| --- | --- |
| app.jsx, index.html | React source and HTML entry point |
| static/ | Browser bundle, CSS, photos, fonts and credits |
| bookings/ | Service and booking models, API, admin, migrations and tests |
| nest/ | Django settings, routes and application entry points |
| sample.json | Nine fictional services loaded on first start |
| package.json, package-lock.json | Frontend dependencies and build script |
| requirements.txt | Backend dependencies for manual setup |

## Manual installation with your own MySQL database

Python 3.12 and MySQL 8 are required.


Create a new database and local user in MySQL as an administrator, substituting a new password.

```sql
CREATE DATABASE booknest CHARACTER SET utf8mb4;
CREATE USER 'nest'@'127.0.0.1' IDENTIFIED BY 'replace-with-random-password';
GRANT ALL ON booknest.* TO 'nest'@'127.0.0.1';
```

In PowerShell from the directory containing manage.py run the following with your own database password. Keep the secret key stable between launches to preserve sessions.

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
$env:MYSQL_PASSWORD = 'replace-with-random-password'
$env:DJANGO_SECRET_KEY = & $python -c "import secrets; print(secrets.token_urlsafe(54))"
& $python manage.py migrate
& $python manage.py loaddata sample.json
& $python manage.py createsuperuser
& $python manage.py runserver 127.0.0.1:8000
```

Load the sample fixture only once on a fresh database. The default database port is 3306 and can be set through MYSQL_PORT. For automated tests grant the same user privileges on test_booknest.* and run `python manage.py test bookings` using the configured environment.

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/. Use Admin → Services to edit listings, rates, photos and ratings. Leave photo blank for the category default. Disable Active to retire a service with booking history. Unreferenced services can be deleted. Edit booking status under Bookings. Customers can cancel confirmed bookings through the start date.

## Frontend changes

With Node.js and npm installed, run these commands from this folder after changing app.jsx.

```powershell
npm.cmd ci
npm.cmd run build
```

Edit static/site.css directly. Sample names, prices, ratings and locations are fictional. Prices are INR, times are India Standard Time. Each listing represents one reservable resource. Barber appointments start hourly from 09:00 to 19:00. Halls use full days and hotels allow up to 30 nights with exclusive checkout. Saved hearts are stored in the current browser. Payment is at the venue.

This is a local development setup. Before internet deployment configure a production server, disable debug, restrict allowed hosts, configure HTTPS and secure cookies, collect static assets and protect all credentials.
