"""Human-friendly date formatting in Russian."""
from datetime import date, timedelta


# Russian month names in genitive case (used after day numbers)
MONTH_NAMES_GENITIVE = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря",
}

# Russian day names in nominative case (used with "в" preposition)
DAY_NAMES = {
    0: "понедельник",
    1: "вторник",
    2: "среда",
    3: "четверг",
    4: "пятница",
    5: "суббота",
    6: "воскресенье",
}

# Day names with accusative case for feminine days (used with "в" + "следующую")
DAY_NAMES_ACCUSATIVE_FEMININE = {
    2: "среду",
    5: "субботу",
    # Sunday is masculine but has accusative form
    6: "воскресенье",
}


def format_date_russian(d: date) -> str:
    """Format a date in Russian format: '28 февраля 2026'.

    Args:
        d: The date to format.

    Returns:
        Formatted date string in Russian.
    """
    month_name = MONTH_NAMES_GENITIVE[d.month]
    return f"{d.day} {month_name} {d.year}"


def format_relative_date(d: date, reference: date) -> str:
    """Format a date relative to a reference date.

    Produces natural-sounding Russian date strings:
    - "сегодня" (today)
    - "завтра" (tomorrow)
    - "вчера" (yesterday)
    - "в четверг" (this Thursday)
    - "в следующий понедельник" (next Monday)
    - "15 марта" (far future/past dates)

    Args:
        d: The date to format.
        reference: The reference date (usually today).

    Returns:
        Human-friendly date string in Russian.
    """
    delta = (d - reference).days

    # Today
    if delta == 0:
        return "сегодня"

    # Tomorrow
    if delta == 1:
        return "завтра"

    # Yesterday
    if delta == -1:
        return "вчера"

    # Get day of week (0 = Monday, 6 = Sunday)
    day_of_week = d.weekday()
    day_name = DAY_NAMES[day_of_week]

    # Calculate start of reference week (Monday)
    ref_week_start = reference - timedelta(days=reference.weekday())
    # Calculate start of target week (Monday)
    target_week_start = d - timedelta(days=d.weekday())

    # Future dates
    if delta > 0:
        # Different year - always show full date
        if d.year != reference.year:
            return format_date_russian(d)

        # This week (within 7 days but not today/tomorrow)
        if target_week_start == ref_week_start:
            return f"в {day_name}"

        # Next week
        if target_week_start == ref_week_start + timedelta(days=7):
            # Use accusative for feminine days
            if day_of_week in DAY_NAMES_ACCUSATIVE_FEMININE:
                return f"в следующую {DAY_NAMES_ACCUSATIVE_FEMININE[day_of_week]}"
            return f"в следующий {day_name}"

        # Far future - same year
        month_name = MONTH_NAMES_GENITIVE[d.month]
        return f"{d.day} {month_name}"

    # Past dates
    # This week (past)
    if target_week_start == ref_week_start:
        month_name = MONTH_NAMES_GENITIVE[d.month]
        return f"{d.day} {month_name}"

    # Far past - same year
    if d.year == reference.year:
        month_name = MONTH_NAMES_GENITIVE[d.month]
        return f"{d.day} {month_name}"

    # Far past - different year
    return format_date_russian(d)


def format_date_range(start: date, end: date) -> str:
    """Format a date range in Russian.

    Examples:
    - Same day: "26 февраля"
    - Same month: "26 февраля - 5 марта"
    - Cross year: "28 декабря 2026 - 5 января 2027"

    Args:
        start: Start date of the range.
        end: End date of the range.

    Returns:
        Formatted date range string in Russian.
    """
    # Single day
    if start == end:
        month_name = MONTH_NAMES_GENITIVE[start.month]
        return f"{start.day} {month_name}"

    # Different years
    if start.year != end.year:
        return f"{format_date_russian(start)} - {format_date_russian(end)}"

    # Same year
    start_month = MONTH_NAMES_GENITIVE[start.month]
    end_month = MONTH_NAMES_GENITIVE[end.month]

    if start.month == end.month:
        return f"{start.day} - {end.day} {start_month}"

    return f"{start.day} {start_month} - {end.day} {end_month}"


def format_time_human(time_str: str) -> str:
    """Format a time string into a human-friendly period of day in Russian.

    Periods:
    - 06:00-11:59: "утром" (morning)
    - 12:00-17:59: "днём" (day/afternoon)
    - 18:00-21:59: "вечером" (evening)
    - 22:00-05:59: "ночью" (night)

    Args:
        time_str: Time string in HH:MM format.

    Returns:
        Human-friendly time period string in Russian.
    """
    try:
        hour = int(time_str.split(":")[0])
    except (ValueError, IndexError):
        return time_str

    if 6 <= hour < 12:
        return "утром"
    elif 12 <= hour < 18:
        return "днём"
    elif 18 <= hour < 22:
        return "вечером"
    else:  # 22-5
        return "ночью"
