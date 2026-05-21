from typing import Tuple, List

from paramiko.channel import ChannelStdinFile, ChannelFile, ChannelStderrFile


# Extended version of IOT_pi/defs/std_streams.py
class StdStreams:
	"""
	Class containing streams created by a SSHClient.exec_command() call
	"""

	stdin: ChannelStdinFile
	stdout: ChannelFile
	stderr: ChannelStderrFile

	def __init__(self, streams: Tuple[ChannelStdinFile, ChannelFile, ChannelStderrFile]):
		self.stdin = streams[0]
		self.stdout = streams[1]
		self.stderr = streams[2]

	def get_stdout_lines(self, blocking: bool) -> List[str]:
		"""
		Returns all the lines contained in the stdout stream as a list.
		blocking: If true, the method blocks until the program exits, then returns all the lines. If false, the method
		only returns the currently available lines.
		"""
		if blocking:
			return self._get_all_lines(self.stdout)
		else:
			return self._get_available_lines(self.stdout)

	def get_stderr_lines(self, blocking: bool) -> List[str]:
		"""
		Returns all the lines contained in the stderr stream as a list.
		blocking: If true, the method blocks until the program exits, then returns all the lines. If false, the method
		only returns the currently available lines.
		"""
		if blocking:
			return self._get_all_lines(self.stderr)
		else:
			return self._get_available_lines(self.stderr)

	def get_exit_status(self) -> int:
		"""
		Returns the exit status received on the stdout stream. If the status hasn't been received yet, returns -1.
		"""
		return self.stdout.channel.exit_status

	def _get_available_lines(self, stream: ChannelFile) -> List[str]:
		bytes_read = b""
		while stream.channel.recv_ready():
			bytes_read += stream.read(1)
		return bytes_read.decode("utf-8").splitlines()

	def _get_all_lines(self, stream: ChannelFile) -> List[str]:
		output = []
		for line in stream.read().decode("utf-8").splitlines():
			output.append(line)
		return output
