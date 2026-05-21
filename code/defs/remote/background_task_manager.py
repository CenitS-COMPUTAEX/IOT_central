import re
import time
from typing import List

from defs.exceptions import RemoteConnectionError
from defs.process_getter.process_getter import ProcessGetter
from defs.process_getter.simple_process_getter import SimpleProcessGetter
from defs.process_getter.standard_process_getter import StandardProcessGetter
from defs.remote.background_task import BackgroundTask
from defs.remote.remote import Remote


class BackgroundTaskManager:
	"""
	Used to run and manage background tasks on a remote device
	"""
	PYTHON_COMMAND_REGEX = r"python3? "
	PYTHON_UNBUFFERED_COMMAND_REGEX = r"python3? -u "
	MAX_REFRESH_ATTEMPTS = 3

	remote: Remote
	process_getter: ProcessGetter

	# List of started background tasks
	background_tasks: List[BackgroundTask]

	def __init__(self, remote: Remote, simplified_process_getter: bool):
		"""
		Creates a new task manager.
		simplified_process_getter: Determines the type of ProcessGetter that will be used to query the status of
		started tasks. If true, it will use simpler commands. This is useful for remote devices that only have a simple
		ps utility that doesn't support arguments.
		"""
		self.remote = remote
		self.background_tasks = []
		if simplified_process_getter:
			self.process_getter = SimpleProcessGetter(remote)
		else:
			self.process_getter = StandardProcessGetter(remote)

	def create_task(self, command: str) -> BackgroundTask:
		"""
		Creates a new background task by executing a command on the background through the nohup utility.
		Said utility must be installed on the remote system.
		Return: The started task
		:raises RemoteConnectionError If the task cannot be created due to a connection error
		"""
		self.remote.exec_command_sync("rm nohup.out")
		streams = self.remote.exec_command_sync(self._get_async_command(command))
		# For some reason, a blocking read will block here until the background command exits
		output = streams.get_stdout_lines(False)[0]
		pid = int(output)
		task = BackgroundTask(self.remote, self.process_getter, pid, "nohup.out")
		self.background_tasks.append(task)
		return task

	def get_active_tasks(self) -> int:
		"""
		Returns the number of background tasks that are still running
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		self._refresh_task_list()
		return len(self.background_tasks)

	def interrupt(self):
		"""
		Sends an interrupt signal to all the background tasks
		:raises RemoteConnectionError If the operation fails on at least one task due to a connection error
		"""
		self._signal_all(False)

	def terminate(self):
		"""
		Sends a terminate signal to all the background tasks
		:raises RemoteConnectionError If the operation fails on at least one task due to a connection error
		"""
		self._signal_all(True)

	def close(self):
		"""
		Closes this object, terminating all background tasks started through it.
		:raises RemoteConnectionError If at least one task couldn't be terminated due to a connection error
		"""
		self.terminate()

	def _refresh_task_list(self):
		"""
		Checks which tasks from the list are still running and removes the ones that are not from the list.
		:raises RemoteConnectionError If the operation fails MAX_REFRESH_ATTEMPTS in a row due to a connection error
		"""
		if len(self.background_tasks) == 0:
			return

		attempts = self.MAX_REFRESH_ATTEMPTS
		pid_list = None
		while pid_list is None:
			try:
				pid_list = self.process_getter.get_pids([task.pid for task in self.background_tasks])
			except RemoteConnectionError:
				attempts -= 1
				if attempts == 0:
					raise
				else:
					time.sleep(0.5)

		i = 0
		while i < len(self.background_tasks):
			current_task = self.background_tasks[i]
			if current_task.pid in pid_list:
				i += 1
			else:
				self.background_tasks.pop(i)

	def _signal_all(self, terminate: bool):
		"""
		Signals all the tasks, calling _refresh_task_list() before and after.
		terminate: If true, SIGTERM will be sent to all the tasks. If false, SIGINT will be sent instead.
		:raises RemoteConnectionError If the operation fails on at least one task due to a connection error
		"""
		self._refresh_task_list()

		error = None
		for task in self.background_tasks:
			try:
				task.terminate() if terminate else task.interrupt()
			except RemoteConnectionError as e:
				error = e

		self._refresh_task_list()
		if error is not None:
			raise error

	def _get_async_command(self, command: str) -> str:
		"""
		Given a command to run, returns its async version using the nohup utility
		"""
		if re.match(self.PYTHON_COMMAND_REGEX, command):
			# Python command, we need to add the -u flag if not present already
			if not re.match(self.PYTHON_UNBUFFERED_COMMAND_REGEX, command):
				command = command.replace("python ", "python -u ")
				command = command.replace("python3 ", "python3 -u ")
		# nohup is supposed to dump the output to a file on its own, but for some reason it still goes to stdout
		# if the redirection isn't manually specified.
		return "nohup " + command + " &> nohup.out & echo $!"
