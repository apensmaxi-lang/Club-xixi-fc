from django.core.exceptions import ValidationError


class PasswordComplexityValidator:
    """Exige las reglas de contraseña de Xixi FC."""

    def validate(self, password, user=None):
        errors = []
        if len(password) < 8:
            errors.append("La contraseña debe tener al menos 8 caracteres.")
        if not any(character.isupper() for character in password):
            errors.append("La contraseña debe incluir una letra mayúscula.")
        if sum(character.isdigit() for character in password) < 2:
            errors.append("La contraseña debe incluir al menos 2 números.")
        if not any(
            not character.isalnum() and not character.isspace()
            for character in password
        ):
            errors.append("La contraseña debe incluir un carácter especial.")
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return (
            "Usa al menos 8 caracteres, una mayúscula, 2 números "
            "y un carácter especial."
        )


def validar_complejidad_password(value):
    PasswordComplexityValidator().validate(value)
    return value
