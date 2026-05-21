from defs.config.action import Action
from defs.enums import ExecutionType
from defs.runners.action_runner import ActionRunner
from defs.runners.local_action_runner import LocalActionRunner
from defs.runners.remote_action_runner import RemoteActionRunner
from defs.runners.remote_background_action_runner import RemoteBackgroundActionRunner


class ActionRunnerFactory:
	"""
	Used to create action runners given an action to run
	"""

	keep_logs: bool

	def __init__(self, keep_logs: bool):
		"""
		Creates a new instance.

		keep_logs: True if the runners should keep existing lines in log files, false if they should be cleared before
		starting a new run.
		"""
		self.keep_logs = keep_logs

	def create(self, runner_id: int, action: Action) -> ActionRunner:
		if action.execution_type == ExecutionType.LOCAL:
			return LocalActionRunner(runner_id, action, self.keep_logs)
		elif action.execution_type == ExecutionType.REMOTE:
			return RemoteActionRunner(runner_id, action, self.keep_logs)
		elif action.execution_type == ExecutionType.REMOTE_BACKGROUND:
			return RemoteBackgroundActionRunner(runner_id, action, self.keep_logs)
		else:
			raise NotImplementedError("Action with execution type " + str(action.execution_type) +
				" has not been implemented.")
