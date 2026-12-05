class AdinehError(Exception):
    """Base domain error."""


class InputValidationError(AdinehError):
    pass


class MissingNutrientError(InputValidationError):
    pass


class MetadataMismatchError(InputValidationError):
    pass


class ModelNotApprovedError(AdinehError):
    pass
