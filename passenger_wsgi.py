"""
passenger_wsgi.py - pintu masuk aplikasi saat dijalankan di hosting (DomCloud / Passenger).
Di laptop tidak dipakai; di sana jalankan:  python web.py
"""
from web import app as application  # noqa: F401
