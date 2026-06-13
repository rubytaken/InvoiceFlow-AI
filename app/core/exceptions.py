class InvoiceFlowError(Exception):
    status_code = 500
    code = "invoiceflow_error"


class UnsupportedFileError(InvoiceFlowError, ValueError):
    status_code = 415
    code = "unsupported_file"


class UploadTooLargeError(InvoiceFlowError, ValueError):
    status_code = 413
    code = "upload_too_large"


class DocumentProcessingError(InvoiceFlowError):
    status_code = 422
    code = "document_processing_error"


class OCRUnavailableError(InvoiceFlowError):
    status_code = 503
    code = "ocr_unavailable"


class DocumentNotFoundError(InvoiceFlowError):
    status_code = 404
    code = "document_not_found"


class ExportError(InvoiceFlowError):
    status_code = 500
    code = "export_error"
