# cPanel "Setup Python App" (Passenger) uchun kirish nuqtasi.
# Startup file: passenger_wsgi.py   |   Application entry point: application
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "chevarim_uz.settings")

from chevarim_uz.wsgi import application  # noqa: E402
