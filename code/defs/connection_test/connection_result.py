from enum import Enum


class ConnectionResultStatus(Enum):
	"""
	Simple status codes for a connection test
	"""
	SUCCESS = 0,
	CONNECTION_ERROR = 1,
	TIMEOUT = 2,
	AUTH_ERROR = 3,
	UNKNOWN_ERROR = 4

	def __str__(self) -> str:
		if self == ConnectionResultStatus.SUCCESS:
			return "Success"
		elif self == ConnectionResultStatus.CONNECTION_ERROR:
			return "Connection error"
		elif self == ConnectionResultStatus.TIMEOUT:
			return "Connection timeout"
		elif self == ConnectionResultStatus.AUTH_ERROR:
			return "Authentication error"
		elif self == ConnectionResultStatus.UNKNOWN_ERROR:
			return "Unknown error"
		else:
			raise ValueError()


class ConnectionResult:
	"""
	Contains the result of a connection test to a remote device
	"""
	status: ConnectionResultStatus
	# If the status involves an error, the corresponding exception is stored here
	exception: Exception | None

	def __init__(self, status: ConnectionResultStatus, exception: Exception | None = None):
		self.status = status
		self.exception = exception

	def __str__(self):
		exception_text: str
		if self.exception is None:
			exception_text = ""
		else:
			exception_text = ": " + str(type(self.exception).__name__) + ": " + str(self.exception)

		return str(self.status) + exception_text
