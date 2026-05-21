from typing import List

from defs.exceptions import RemoteOperationError, RemoteConnectionError
from defs.process_getter.process_getter import ProcessGetter


class StandardProcessGetter(ProcessGetter):
	"""
	Regular process getter. Assumes the remote device has a fully functioning `ps` utility that supports the -p and
	-o arguments.
	"""
	PS_EXCEPTION_MESSAGE = "Error running \"ps\" command to get process status. If the remote's ps utility does " \
		"not support command arguments, add the <SimplifiedPs>true</SimplifiedPs> config option to its action."

	def check_pid(self, pid: int) -> bool:
		cmd_result = self.remote.exec_command_sync("ps -p " + str(pid) + " -o pid")
		exit_status = cmd_result.get_exit_status()
		if exit_status != 0 and exit_status != 1:
			if len(cmd_result.get_stderr_lines(True)) > 0:
				raise RemoteOperationError(self.PS_EXCEPTION_MESSAGE)
			else:
				# This sometimes happens randomly, probably just a connection error
				raise RemoteConnectionError()

		return exit_status == 0

	def get_pids(self, pids: List[int]) -> List[int]:
		pid_string = ",".join([str(pid) for pid in pids])

		cmd_result = self.remote.exec_command_sync("ps -p " + pid_string + " -o pid")
		exit_status = cmd_result.get_exit_status()
		if exit_status != 0 and exit_status != 1:
			if len(cmd_result.get_stderr_lines(True)) > 0:
				raise RemoteOperationError(self.PS_EXCEPTION_MESSAGE)
			else:
				# This sometimes happens randomly, probably just a connection error
				raise RemoteConnectionError()

		pid_list_str = cmd_result.get_stdout_lines(True)
		# Remove header
		pid_list_str.pop(0)
		return [int(pid) for pid in pid_list_str]
