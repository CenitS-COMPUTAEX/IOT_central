from enum import Enum


class ExecutionType(Enum):
	LOCAL = 1,
	REMOTE = 2,
	REMOTE_BACKGROUND = 3

	@classmethod
	def from_str(cls, string: str):
		if string.upper() == cls.LOCAL.name:
			return cls.LOCAL
		elif string.upper() == cls.REMOTE.name:
			return cls.REMOTE
		elif string.upper() == cls.REMOTE_BACKGROUND.name or string.upper() == "REMOTEBACKGROUND":
			return cls.REMOTE_BACKGROUND
		else:
			raise ValueError()
