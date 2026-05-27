from datetime import datetime

def calculate_penalty(deadline, submitted_at, max_marks):

    # Handle both string and date
    if isinstance(deadline, str):
        deadline_date = datetime.strptime(deadline, "%Y-%m-%d").date()
    else:
        deadline_date = deadline

    submitted_date = datetime.strptime(submitted_at, "%Y-%m-%d %H:%M:%S").date()

    late_days = (submitted_date - deadline_date).days

    # ✅ No late
    if late_days <= 0:
        return 0, max_marks

    # ✅ Penalty per day
    penalty_per_day = 2
    auto_marks = max_marks - (late_days * penalty_per_day)

    # ✅ Minimum marks = 50% of max_marks
    min_marks = max_marks * 0.5

    if auto_marks < min_marks:
        auto_marks = min_marks

    return late_days, int(auto_marks)