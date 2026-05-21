from abc import ABC, abstractmethod
from typing import List

from defs.remote.remote import Remote


class ProcessGetter(ABC):
	"""
	Class used to search for one or more processes among the ones running on a remote device.
	The device must have the `ps` utility installed.
	"""

	remote: Remote

	def __init__(self, remote: Remote):
		self.remote = remote

	@abstractmethod
	def check_pid(self, pid: int) -> bool:
		"""
		Checks if the specified PID is currently running on the remote device
		:raises RemoteConnectionError If the check fails due to a connection error
		"""
		...

	@abstractmethod
	def get_pids(self, pids: List[int]) -> List[int]:
		"""
		Given a list of PIDs, returns the ones that are currently running on the remote device
		:raises RemoteConnectionError If the check fails due to a connection error
		"""
		...
