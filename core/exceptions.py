class BankingException(Exception):
    """Base exception for banking operations."""
    pass


class InsufficientFundsException(BankingException):
    """Raised when withdrawal exceeds balance."""
    pass


class AccountNotFoundException(BankingException):
    """Raised when account doesn't exist."""
    pass


class AccountInactiveException(BankingException):
    """Raised when operating on inactive account."""
    pass


class UnauthorizedException(BankingException):
    """Raised when user lacks permission."""
    pass


class InvalidAmountException(BankingException):
    """Raised when amount is invalid."""
    pass
