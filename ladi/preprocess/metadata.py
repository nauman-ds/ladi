"""
Metadata extraction utilities for interferogram parameters.
"""

import os
import re
from datetime import datetime

import numpy as np


def extract_heading_angle(filepath):
    """
    Extract heading angle from interferogram text file and convert to radians.

    Args:
        filepath (str): Path to the interferogram text file

    Returns:
        float: Heading angle in radians (rounded to 3 decimal places)
    """
    with open(filepath, 'r') as file:
        for line in file:
            if 'Heading:' in line:
                heading_deg = float(line.split(':')[1].strip())
                return round(np.radians(heading_deg), 3)

    raise ValueError(f"No 'Heading:' entry found in {filepath}")


def get_all_heading_angles(filepaths):
    """
    Extract heading angles from multiple text files.

    Args:
        filepaths (list): List of paths to interferogram text files

    Returns:
        list: List of heading angles in radians
    """
    return [extract_heading_angle(filepath) for filepath in filepaths]


def extract_dates_from_path(filepath):
    """
    Extract reference and secondary dates from an interferogram name or file path.
    The first two 8-digit dates (YYYYMMDD, optionally followed by 'T...') in the file name are used.

    Args:
        filepath (str): Path to an interferogram file, or the interferogram name

    Returns:
        tuple: (reference_date, secondary_date) as datetime objects
    """
    filename = os.path.basename(filepath)
    dates = re.findall(r'(?<!\d)(\d{8})(?!\d)', filename)
    if len(dates) < 2:
        raise ValueError(f"Could not find two YYYYMMDD dates in '{filename}'")
    return datetime.strptime(dates[0], '%Y%m%d'), datetime.strptime(dates[1], '%Y%m%d')
