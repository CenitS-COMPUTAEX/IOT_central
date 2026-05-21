from threading import Lock, Thread
from typing import IO

from paramiko.channel import ChannelFile


class StreamsToFile:
	"""
	Allows reading data from a pair of remote streams (stdout and stderr) into a file in real time.
	"""

	file: IO
	stdout: ChannelFile
	stderr: ChannelFile
	stdout_thread: Thread
	stderr_thread: Thread
	# Used to prevent both channels from writing lines at the same time
	file_lock: Lock
	done: bool

	def __init__(self, file: IO, stdout: ChannelFile, stderr: ChannelFile):
		self.file = file
		self.stdout = stdout
		self.stderr = stderr
		self.file_lock = Lock()
		self.done = False

	def run(self):
		"""
		Start printing the output to the set output file
		"""
		Thread(target=self._run_and_wait).start()

	def is_done(self) -> bool:
		"""
		Returns true if the operation is complete (the remote program exited and all the data has been written to
		the output file)
		"""
		return self.done

	def wait_until_done(self):
		"""
		Returns once the operation is complete (the remote program exited and all the data has been written to
		the output file)
		"""
		self.stdout_thread.join()
		self.stderr_thread.join()

	def _run_and_wait(self):
		self.stdout_thread = Thread(target=self._run_single_channel, args=[self.stdout])
		self.stderr_thread = Thread(target=self._run_single_channel, args=[self.stderr])
		self.stdout_thread.start()
		self.stderr_thread.start()
		self.wait_until_done()
		self.done = True

	def _run_single_channel(self, channel: ChannelFile):
		"""
		Reads from a single channel in a continuous way, writing the output to a file. This method won't return until
		the channel is closed, so it should be run on a separate thread.
		"""
		while not channel.channel.exit_status_ready():
			# This line break replacement is necessary to prevent extra blank lines from beind added. No idea why.
			read_string = channel.readline().replace("\r\n", "\n")

			# Since there's no way to know if calling readline() is going to block, we read the rest of the available
			# data one byte at a time
			read_bytes = b""
			while channel.channel.recv_ready():
				read_bytes += channel.read(1)
			read_string += read_bytes.decode("utf-8").replace("\r\n", "\n")

			with self.file_lock:
				self.file.write(read_string)
				self.file.flush()
