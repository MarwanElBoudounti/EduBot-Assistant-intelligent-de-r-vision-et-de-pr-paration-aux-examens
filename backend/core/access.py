"""Role checks used by views. Authorization is never left to the template alone."""

STUDENT = "student"
TEACHER = "teacher"
ADMIN = "admin"
ROLE_CHOICES = (
    (STUDENT, "Étudiant"),
    (TEACHER, "Enseignant"),
    (ADMIN, "Administrateur"),
)


def role_of(user) -> str | None:
    if not getattr(user, "is_authenticated", False):
        return None
    profile = getattr(user, "profile", None)
    if profile is not None:
        return profile.role
    if user.is_superuser:
        return ADMIN
    return STUDENT


def is_admin(user) -> bool:
    return bool(getattr(user, "is_superuser", False) or role_of(user) == ADMIN)


def is_teacher(user) -> bool:
    return is_admin(user) or role_of(user) == TEACHER
