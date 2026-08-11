class DomainError(Exception):
    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(DomainError):
    def __init__(self, message: str = "资源不存在") -> None:
        super().__init__(message, "not_found")


class PermissionDeniedError(DomainError):
    def __init__(self, message: str = "权限不足") -> None:
        super().__init__(message, "permission_denied")


class ValidationError(DomainError):
    def __init__(self, message: str = "验证失败") -> None:
        super().__init__(message, "validation_error")


class ExternalServiceError(DomainError):
    def __init__(self, message: str = "外部服务不可用") -> None:
        super().__init__(message, "external_service_error")
