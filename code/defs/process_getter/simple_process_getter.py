import re
from typing import List

from defs.exceptions import RemoteOperationError, RemoteConnectionError
from defs.process_getter.process_getter import ProcessGetter


class SimpleProcessGetter(ProcessGetter):
	"""
	Simplified process getter. It only requires that `ps` is installed on the remote system. It doesn't need to have
	support for program arguments.
	"""
	PID_REGEX = r"^ *([0-9]+) "
	PS_EXCEPTION_MESSAGE = "Error running \"ps\" command to get process status. Make sure the remote device has the " \
		"ps utility installed."

	def check_pid(self, pid: int) -> bool:
		pid_str = str(pid)
		# Since output is padded to the left, we need to determine how the PID will be displayed to search for it.
		str_to_search = "^" + " " * (5 - len(pid_str)) + pid_str

		cmd_result = self.remote.exec_command_sync("ps | grep \"" + str_to_search + "\"")
		exit_status = cmd_result.get_exit_status()
		if exit_status != 0 and exit_status != 1:
			stderr_lines = cmd_result.get_stderr_lines(True)
			if len(stderr_lines) > 0:
				raise RemoteOperationError(self.PS_EXCEPTION_MESSAGE + " Stderr: " + "\n".join(stderr_lines))
			else:
				# This sometimes happens randomly, probably just a connection error
				raise RemoteConnectionError()

		return exit_status == 0

	def get_pids(self, pids: List[int]) -> List[int]:
		res = []

		cmd_result = self.remote.exec_command_sync("ps")
		if cmd_result.get_exit_status() != 0:
			stderr_lines = cmd_result.get_stderr_lines(True)
			if len(stderr_lines) > 0:
				raise RemoteOperationError(self.PS_EXCEPTION_MESSAGE + " Stderr: " + "\n".join(stderr_lines))
			else:
				# This sometimes happens randomly, probably just a connection error
				raise RemoteConnectionError()

		output = cmd_result.get_stdout_lines(True)

		# Remove header
		output.pop(0)
		for line in output:
			match = re.match(self.PID_REGEX, line)
			if match:
				pid = int(match.group(1))
				if pid in pids:
					res.append(pid)
			else:
				raise ValueError("Cannot find PID in ps output line: " + line)
		return res
