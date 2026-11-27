"""Limits of the analytics mode. Kept here, not in core.limits, so that the folder can be deleted on its own."""

MAX_FILES = 200
MAX_FILE_BYTES = 2 * 1024 * 1024  # a report of a 500-finding run is about 100 kB
