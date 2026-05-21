import traceback
from asyncio import Future
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from time import sleep
from typing import List, Dict, Optional

from defs.config.config import Config as Cfg
from defs.enums import ExecutionType
from defs.exceptions import RemoteConnectionError
from defs.runners.action_runner import ActionRunner
from defs.runners.action_runner_factory import ActionRunnerFactory


class MainRunner:
	"""
	Class used to coordinate running all the tasks defined on the config
	"""
	# Commands
	CMD_STATUS = ["status", "s"]
	CMD_STOP_ALL = ["stop", "t"]

	config: Cfg
	lock: Lock
	finished_runners: int
	runner_list = List[ActionRunner]
	# Keeps track of which runners are already finished (True if finished, false if not)
	runner_status_list = List[bool]

	def __init__(self):
		self.config = Cfg.get()

	def run(self, continue_run: bool):
		"""
		Starts running all the defined actions

		continue_run: If true, a previously interrupted run will be resumed. Log files will not be cleared before
		appending new output.
		"""
		print("Starting all actions...")
		self.finished_runners = 0
		self.runner_list = []
		self.runner_status_list = []
		self.lock = Lock()

		has_remote_background_actions = False
		try:
			for action in self.config.actions:
				runner = ActionRunnerFactory(continue_run).create(len(self.runner_list), action)
				self.runner_list.append(runner)
				self.runner_status_list.append(False)
				runner.run(callback=self.on_runner_exit)  # Unhandled exception: RemoteError
				print("Action \"" + action.name + "\" started")

				if action.execution_type == ExecutionType.REMOTE_BACKGROUND:
					has_remote_background_actions = True
			print("All actions have been started")
			self.input_loop()
		except KeyboardInterrupt:
			print("Stopping running actions...")
			self.stop_all()
		if has_remote_background_actions:
			print("Waiting for worker threads to finish...")

	def input_loop(self):
		"""
		Waits for user input and performs the requested actions
		"""
		# Before blocking on input(), we need to wait for certain code to complete on the subprocesses.
		# If we block immediately, process end callbacks don't happen until the user inputs something.
		# Adding a delay allows callbacks from processes that exited immediately to happen.
		# Also, for some reason sklearn imports get stuck forever if input() is run before at least one of them finishes.
		sleep(3)
		if False in self.runner_status_list:
			print("\nYou may now run any of the following commands:")
			self.print_commands()
			try:
				while False in self.runner_status_list:
					command = input()
					if command in self.CMD_STATUS:
						self.print_status()
					elif command in self.CMD_STOP_ALL:
						self.stop_all()
					elif command == "":
						pass
					else:
						print("Unrecognized command. Valid commands are:")
						self.print_commands()
			except KeyboardInterrupt:
				print("Stopping running actions...")
				self.stop_all()

	def print_commands(self):
		"""
		Prints the list of commands the user can run
		"""
		print(self.CMD_STATUS[0] + " / " + self.CMD_STATUS[1] + ": Show the status of all the actions")
		print(self.CMD_STOP_ALL[0] + " / " + self.CMD_STOP_ALL[1] + ": " + "Stop all the running actions and exit")
		print("")

	def print_status(self):
		"""
		Prints the status of all the runners
		"""
		status_str = []
		for i, runner in enumerate(self.runner_list):
			try:
				status_str.append("Running" if runner.is_running() else "Done")
			except RemoteConnectionError:
				status_str.append("Connection error")

		print("Action status:")
		for i, runner in enumerate(self.runner_list):
			print(runner.action.name + ": " + status_str[i])
		print(str(self.finished_runners) + "/" + str(len(self.runner_list)) + " actions completed")
		print("")

	def stop_all(self):
		"""
		Stops all the active runners
		"""
		with ThreadPoolExecutor() as executor:
			# Maps Future instances to their associated runner, so it can be retrieved later.
			futures: Dict[Future, ActionRunner] = {}
			for runner in self.runner_list:
				futures[executor.submit(runner.stop)] = runner
			exception = None
			for future in as_completed(futures):
				future_exception = future.exception()
				if future_exception is not None:
					exception = future_exception
		if exception is not None:
			print("Warning: Some actions couldn't be stopped due to an error. Try again later. "
				"Exception from the most recent failure:")
			traceback.print_exception(exception)

	def on_runner_exit(self, runner_id: int, action_name: str, exit_code: Optional[int]):
		"""
		Callback run by runners after they exit
		exit_code: Status code returned by the program, or None if unavailable.
		"""
		with self.lock:
			self.runner_status_list[runner_id] = True
			self.finished_runners += 1
			print_msg: str
			if exit_code is None:
				print_msg = "Action \"" + action_name + "\" finished"
			elif exit_code == 0:
				print_msg = "Action \"" + action_name + "\" successfully finished"
			else:
				print_msg = "Warning: Action \"" + action_name + "\" finished with status " + str(exit_code)
			print_msg += " (" + str(self.finished_runners) + "/" + str(len(self.runner_list)) + ")"
			if self.finished_runners == len(self.runner_list):
				print_msg += "\nAll actions finished. Press enter to exit."
			print(print_msg)
