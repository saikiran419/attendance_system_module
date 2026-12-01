from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from accounts.models import User

from .models import Student


@transaction.atomic
def create_student_with_account(**fields):
    """
    Create the Student profile and its login account together.
    The Student ID is the username. The supplied password is hashed by Django.
    """
    student_id = fields["student_id"]
    password = fields.pop("password")
    if User.objects.filter(username=student_id).exists():
        raise ValidationError({"student_id": "This Student ID is already in use."})
    try:
        user = User(
            username=student_id,
            role=User.Role.STUDENT,
            first_name=fields.get("full_name", "")[:150],
            email=fields.get("email", ""),
            must_change_password=True,
        )
        user.set_password(password)
        user.save()
        return Student.objects.create(user=user, **fields)
    except IntegrityError:
        raise ValidationError({"student_id": "This Student ID is already in use."})


def deactivate_student(student):
    """Soft-delete: keeps attendance history but blocks login."""
    with transaction.atomic():
        student.is_active = False
        student.save(update_fields=["is_active"])
        student.user.is_active = False
        student.user.save(update_fields=["is_active"])
