class ProviderError(Exception):
    code = "provider_error"


class Unreachable(ProviderError):
    code = "unreachable"


class ModelMissing(ProviderError):
    code = "model_missing"


class ContextTooSmall(ProviderError):
    code = "context_too_small"


class UpdateCheckFailed(ProviderError):
    code = "update_check_failed"


class ProviderTimeout(ProviderError):
    code = "timeout"


class MalformedReply(ProviderError):
    code = "malformed_reply"
