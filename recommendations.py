
def generate_recommendations(studytime, absences, freetime, health):
    """
    Generate transparent, rule-based study suggestions.

    These rules are illustrative product rules, not validated
    educational or medical conclusions.
    """
    recommendations = []

    # Rule 1: Weekly study-time category
    if studytime == 1:
        recommendations.append(
            "Try building a consistent daily study habit, "
            "starting with a short, manageable study session."
        )
    elif studytime == 2:
        recommendations.append(
            "Consider following a regular weekly study schedule "
            "and reviewing lessons in short sessions."
        )
    elif studytime >= 3:
        recommendations.append(
            "Continue maintaining a study routine and review "
            "important topics regularly."
        )

    # Rule 2: School absences
    if absences >= 10:
        recommendations.append(
            "If you have missed classes, review the material "
            "you missed and ask a teacher for help catching up."
        )
    elif absences >= 5:
        recommendations.append(
            "Try to keep up with missed classwork and maintain "
            "regular attendance where possible."
        )
    else:
        recommendations.append(
            "Keep track of assignments and review class notes "
            "regularly to stay up to date."
        )

    # Rule 3: Free time after school
    if freetime <= 2:
        recommendations.append(
            "Try to balance study with sufficient breaks and "
            "relaxation time."
        )
    elif freetime >= 4:
        recommendations.append(
            "Consider setting aside a consistent portion of "
            "your available free time for study and revision."
        )

    # Rule 4: Self-reported health rating
    if health <= 2:
        recommendations.append(
            "Make time for rest and look after your well-being. "
            "If you are concerned about your health, consider "
            "speaking with a trusted adult or an appropriate "
            "health professional."
        )
    elif health == 3:
        recommendations.append(
            "Try to maintain a balanced routine that includes "
            "rest, regular meals, and time to relax."
        )
    else:
        recommendations.append(
            "Continue making time for rest and healthy daily habits."
        )

    return recommendations
