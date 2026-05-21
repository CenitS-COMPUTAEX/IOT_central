"""
Custom exceptions
"""


class ConfigurationError(Exception):
	"""
	Thrown when the configuration passed to the program is invalid or incorrect
	"""
	pass


class RemoteConnectionError(Exception):
	"""
	Thrown when a remote connection fails, even after attempting to reconnect.
	"""
	pass


class RemoteOperationError(Exception):
	"""
	Thrown when a remote operation fails due to something other than a connection error
	"""
	pass
