import os
import signal
from subprocess import Popen, STDOUT, TimeoutExpired, DEVNULL

from defs.config.action import Action

if os.name == "nt":
	from subprocess import CREATE_NEW_PROCESS_GROUP
from threading import Thread
from typing import Callable, Optional

from defs.config.config import Config as Cfg
from defs.runners.action_runner import ActionRunner


class LocalActionRunner(ActionRunner):
	"""
	Runs an action on the local device
	"""
	# Seconds to wait after sending SIGTERM to a process before sending SIGKILL
	TERMINATE_TIMEOUT = 2
	# Flags to use when creating subprocesses. Windows requires a certain flag to allow sending signals to them.
	if os.name == "nt":
		POPEN_CREATION_FLAGS = CREATE_NEW_PROCESS_GROUP
	else:
		POPEN_CREATION_FLAGS = 0

	subprocess: Popen
	# True if the action finished
	done: bool

	def __init__(self, _id: int, action: Action, keep_logs: bool):
		super().__init__(_id, action, keep_logs)
		self.done = False

	def run(self, callback: Callable[[int, str, Optional[int]], None]):
		Thread(target=self._run_and_wait, args=[callback]).start()

	def stop(self) -> bool:
		if os.name == "nt":
			self.subprocess.send_signal(signal.CTRL_C_EVENT)
		else:
			self.subprocess.send_signal(signal.SIGINT)
		try:
			self.subprocess.wait(Cfg.get().stop_timeout)
			return True
		except TimeoutExpired:
			self.subprocess.terminate()
			try:
				self.subprocess.wait(self.TERMINATE_TIMEOUT)
			except TimeoutExpired:
				self.subprocess.kill()
			return False

	def is_running(self) -> bool:
		return not self.done

	def _run_and_wait(self, callback: Callable[[int, str, Optional[int]], None]):
		"""
		Runs the action, waits until it's over and then calls the callback function. Must be run on a separate thread
		since it's a blocking method.
		Output will be written to a file.
		"""
		stdout = self._get_output_file_stream(not self.keep_logs) if self.action.log else DEVNULL
		self.subprocess = Popen(self.action.cmd, stdout=stdout, stderr=STDOUT, cwd=self.action.cwd,
			creationflags=self.POPEN_CREATION_FLAGS)
		self.subprocess.wait()
		self.done = True
		callback(self.id, self.action.name, self.subprocess.returncode)
