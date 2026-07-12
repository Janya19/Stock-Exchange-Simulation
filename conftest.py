# conftest.py
# This file is used to register the root directory in the Python search path during testing.
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
