import time
from threading import Thread
from typing import Callable, Optional

from defs.config.action import Action
from defs.config.config import Config as Cfg
from defs.remote.remote import Remote
from defs.remote.streams_to_file import StreamsToFile
from defs.runners.action_runner import ActionRunner
from defs.std_streams import StdStreams


class RemoteActionRunner(ActionRunner):
	"""
	Runs an action on a remote device while keeping the connection open
	"""
	# NOTE: This is only closed if stop() is run
	_remote: Remote
	streams: StdStreams
	retcode_received: bool

	def __init__(self, _id: int, action: Action, keep_logs: bool):
		super().__init__(_id, action, keep_logs)
		self._remote = Remote.from_device(action.remote_device)

	def run(self, callback: Callable[[int, str, int], None]):
		self._remote.connect()
		self.retcode_received = False
		Thread(target=self._run_and_wait, args=[callback]).start()

	def stop(self):
		self.streams.stdin.channel.send(b"\x03")
		time_start = time.time()
		time_limit = time_start + Cfg.get().stop_timeout
		while not self.retcode_received and time.time() < time_limit:
			time.sleep(0.5)
		if self.retcode_received:
			self._remote.close()
			return True
		else:
			self._remote.close()
			return False

	def is_running(self) -> bool:
		return self.retcode_received

	def _run_and_wait(self, callback: Callable[[int, str, Optional[int]], None]):
		"""
		Runs the action, waits until it's over and then calls the callback function. Must be run on a separate thread
		since it's a blocking method.
		Output will be written to a file.
		"""
		self._remote.set_cwd(self.action.cwd)
		self.streams = self._remote.exec_command_async(self.action.cmd)
		if self.action.log:
			with self._get_output_file_stream(not self.keep_logs) as f:
				streams_to_file = StreamsToFile(f, self.streams.stdout, self.streams.stderr)
				streams_to_file.run()

				# Doesn't return until the program exits
				retcode = self.streams.stdout.channel.recv_exit_status()
				self.retcode_received = True
				# Wait until all the output has been read before continuing, since that will close the file
				streams_to_file.wait_until_done()
		else:
			# Simply wait for the program to finish
			retcode = self.streams.stdout.channel.recv_exit_status()
			self.retcode_received = True

		callback(self.id, self.action.name, retcode)
