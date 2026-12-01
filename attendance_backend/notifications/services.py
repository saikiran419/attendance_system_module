def build_message(notification_type, part, attendance=None):
    if part == "title":
        return "Marked absent" if notification_type == "ABSENT" else "Attendance corrected"
    date_text = attendance.attendance_date.strftime("%d-%m-%Y")
    if notification_type == "ABSENT":
        return (
            f"Dear Student, you have been marked ABSENT on {date_text}. "
            "Please contact your faculty if you believe this is incorrect."
        )
    return (
        f"Dear Student, your attendance for {date_text} has been corrected to PRESENT. "
        "No action is needed."
    )
