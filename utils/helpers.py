"""Date conventions used by the shop’s symbolic crystal guide."""
from datetime import date

# The first day of each new sign in our fixed month/day calendar.
SIGNS = (
    (20, "Aquarius"), (19, "Pisces"), (21, "Aries"), (20, "Taurus"),
    (21, "Gemini"), (21, "Cancer"), (23, "Leo"), (23, "Virgo"),
    (23, "Libra"), (23, "Scorpio"), (22, "Sagittarius"), (22, "Capricorn"),
)


def _date(value):
    return date.fromisoformat(value) if isinstance(value, str) else value


def get_zodiac_sign(dob):
    birth = _date(dob)
    start, sign = SIGNS[birth.month - 1]
    return sign if birth.day >= start else SIGNS[birth.month - 2][1]


def reduction_path(value):
    """Keep master numbers, including intermediate sums such as 29 → 11."""
    path = [value]
    while value > 9 and value not in (11, 22, 33):
        value = sum(map(int, str(value)))
        path.append(value)
    return path


def calculate_root_number(dob):
    return reduction_path(_date(dob).day)[-1]


def date_digit_sum(dob):
    return sum(map(int, _date(dob).strftime("%Y%m%d")))


def calculate_destiny_number(dob):
    return reduction_path(date_digit_sum(dob))[-1]
