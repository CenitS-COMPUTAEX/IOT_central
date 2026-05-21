import time
from threading import Thread, Lock
from typing import Callable, Optional

from defs.config.action import Action
from defs.config.config import Config as Cfg
from defs.exceptions import RemoteConnectionError
from defs.remote.background_task import BackgroundTask
from defs.remote.background_task_manager import BackgroundTaskManager
from defs.remote.remote import Remote
from defs.runners.action_runner import ActionRunner


class RemoteBackgroundActionRunner(ActionRunner):
	"""
	Runs an action on a remote device in background mode, periodically reading its output file.
	"""
	# NOTE: This is never closed. Multithreading and having a separate loop reading output makes it hard to know when
	# it's safe to close it.
	_remote: Remote
	_manager: BackgroundTaskManager
	task: BackgroundTask

	callback: Callable[[int, str, int], None]
	# To ensure the callback isn't run twice
	callback_run: bool
	callback_lock: Lock

	first_output: bool
	# True if the action has already been stopped successfully
	stopped: bool

	def __init__(self, _id: int, action: Action, keep_logs: bool):
		super().__init__(_id, action, keep_logs)
		self._remote = Remote.from_device(action.remote_device)
		self._manager = BackgroundTaskManager(self._remote, self.action.simplified_ps)
		self.callback_run = False
		self.callback_lock = Lock()
		self.first_output = True
		self.stopped = False

	def run(self, callback: Callable[[int, str, Optional[int]], None]):
		self._remote.connect()
		self._remote.set_cwd(self.action.cwd)
		self.task = self._manager.create_task(self.action.cmd)
		self.callback = callback
		if self.action.remote_background_update or self.action.log:
			Thread(target=self._loop).start()

	def stop(self):
		if self.stopped:
			return

		try:
			self.task.interrupt()
		except RemoteConnectionError:
			print("Error: Action \"" + self.action.name + "\" couldn't be stopped due to a connection error. "
				"Try again later.")
		time_start = time.time()
		time_limit = time_start + Cfg.get().stop_timeout

		active = True
		while active and time.time() < time_limit:
			time.sleep(1)
			try:
				active = self.task.active()
			except RemoteConnectionError:
				# We can just retry
				pass

		if active:
			# This also terminates the task if it was still runnning
			self._manager.close()
			self.run_callback(-1)
		else:
			self.run_callback(0)
			self._manager.close()
		self.stopped = True

		# _loop() is still running at this point, and is responsible for reading whatever output might be left

	def is_running(self) -> bool:
		active = self.task.active()
		if not active and not self.action.remote_background_update:
			# The callback won't be run by _loop, so we run it here
			self.run_callback(None)
		return active

	def _loop(self):
		"""
		Continuously runs _communicate() every X seconds (set in the config).
		This method does not return until the task exits, so it should be called on a separate thread.
		"""
		done = False
		delay = Cfg.get().remote_background_update_delay
		while not done:
			time.sleep(delay)
			try:
				done = self._communicate()
			except RemoteConnectionError:
				# Ignore, we'll retry later
				pass

	def _communicate(self) -> bool:
		"""
		Writes the output of the task to the log file. Also checks if the task has finished, calling the callback
		function if so.
		Return: True if the task has finished, false if not
		:raises RemoteConnectionError If a connection error takes place
		"""
		if self.action.log:
			with self._get_output_file_stream(not self.keep_logs and self.first_output) as f:
				f.write(self.task.read_output_next())
			self.first_output = False

		if self.action.remote_background_update:
			if self.task.active():
				return False
			else:
				self.run_callback(None)
				return True
		else:
			return False

	def run_callback(self, exit_code: Optional[int]):
		"""
		Runs the task completed callback in a thread-safe way that ensures it doesn't get run twice
		"""
		with self.callback_lock:
			if not self.callback_run:
				self.callback(self.id, self.action.name, exit_code)
				self.callback_run = True
