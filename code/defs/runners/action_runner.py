import os
from abc import ABC, abstractmethod
from typing import Callable, TextIO, Optional

from defs.config.action import Action
from defs.config.config import Config as Cfg


class ActionRunner(ABC):
	"""
	Base class for runners that run a certain action. Those actions are run asynchronously, so they can be terminated
	at any time.
	"""

	# Unique ID used to identify each runner
	id: int
	# Action to run
	action: Action
	# True if existing lines in log files should be kept
	keep_logs: bool

	def __init__(self, _id: int, action: Action, keep_logs: bool):
		self.id = _id
		self.action = action
		self.keep_logs = keep_logs

	@abstractmethod
	def run(self, callback: Callable[[int, str, Optional[int]], None]):
		"""
		Runs the current action
		callback: Function to run after the action is completed. Parameters: Runner ID, action name and
		exit code (if available).
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		...

	@abstractmethod
	def stop(self) -> bool:
		"""
		Attempts to terminate the current action. If it takes longer to do so than the timeout specified on the
		config, kills it.
		Return: True if the action exited on its own, false if it was killed.
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		...

	@abstractmethod
	def is_running(self) -> bool:
		"""
		Return: True if the action is still running, false if it's not.
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		...

	def _get_output_file_stream(self, truncate: bool = True) -> TextIO:
		"""
		Gets the output stream the action's output should be redirected to.
		Truncate: If true, the file will be truncated if it already exists.
		"""
		return open(os.path.join(Cfg.get().log_folder, self.action.name + ".txt"), "w" if truncate else "a")
