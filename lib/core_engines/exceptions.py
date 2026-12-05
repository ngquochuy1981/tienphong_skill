"""Custom exceptions for the Antigravity document engine layer."""


class DocumentEngineError(Exception):
    """Base exception cho mọi lỗi engine."""


class PasswordProtectedError(DocumentEngineError):
    """File bị mã hóa hoặc yêu cầu mật khẩu."""


class CorruptedFileError(DocumentEngineError):
    """File bị hỏng hoặc không đúng định dạng."""


class TemplateError(DocumentEngineError):
    """File template không tìm thấy, không hợp lệ, hoặc lỗi placeholder."""


class ExtractionError(DocumentEngineError):
    """Trích xuất nội dung thất bại."""


class UnsupportedFormatError(DocumentEngineError):
    """Định dạng file không được engine này hỗ trợ."""
