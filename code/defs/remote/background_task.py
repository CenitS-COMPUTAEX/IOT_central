from signal import Signals

from defs.process_getter.process_getter import ProcessGetter
from defs.remote.remote import Remote


class BackgroundTask:
	"""
	Stores information about a task running on the background of a device
	"""

	# Remote instance used to interact with the device
	remote: Remote
	# Used to check if the task is still running
	process_getter: ProcessGetter
	# PID of the background task
	pid: int
	# Name of the file where the output of the task is being written to, relative to the cwd in the Remote object
	remote_output_file_path: str

	# Total number of bytes read from output file so far
	output_bytes_read: int

	def __init__(self, remote: Remote, process_getter: ProcessGetter, pid: int, remote_output_file_path: str):
		self.remote = remote
		self.process_getter = process_getter
		self.pid = pid
		self.remote_output_file_path = remote_output_file_path
		self.output_bytes_read = 0

	def active(self) -> bool:
		"""
		Returns true if the task is still active, or false if it finished
		:raises RemoteConnectionError If the check fails due to a connection error
		"""
		return self.process_getter.check_pid(self.pid)

	def interrupt(self):
		"""
		Requests that the background task exits by sending a keyboard interrupt
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		self.remote.send_signal(Signals.SIGINT, self.pid)

	def terminate(self):
		"""
		Terminates the background task
		:raises RemoteConnectionError If the operation fails due to a connection error
		"""
		self.remote.send_signal(Signals.SIGTERM, self.pid)

	def read_output_next(self) -> str:
		"""
		Reads the output file of the background task, from the last byte that was read when this method was last
		called (exclusive) until the end of the file.
		Return: Bytes read from the file, as an utf-8 string.
		:raises RemoteConnectionError If the output cannot be read due to a connection error
		"""
		result_bytes = self.remote.exec_command_sync("dd if=" + self.remote_output_file_path + " ibs=1 skip=" +
			str(self.output_bytes_read) + " status=none").stdout.read()
		self.output_bytes_read += len(result_bytes)
		return result_bytes.decode("utf-8")
