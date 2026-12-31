class ProviderError(Exception):
    code = "provider_error"


class Unreachable(ProviderError):
    code = "unreachable"


class ModelMissing(ProviderError):
    code = "model_missing"


class ProviderTimeout(ProviderError):
    code = "timeout"


class MalformedReply(ProviderError):
    code = "malformed_reply"
