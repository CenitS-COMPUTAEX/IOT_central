import os
import socket
import time

import paramiko
from paramiko.client import SSHClient
from paramiko.ssh_exception import SSHException, NoValidConnectionsError

from defs.config.device import Device
from defs.exceptions import RemoteConnectionError
from defs.std_streams import StdStreams


# Partially based on IOT_pi/defs/remote.py
class Remote:
	"""
	Class used to perform remote operations on a different device. It is assumed the remote device is a Unix system,
	but the class might work on Windows too.
	"""
	# Maximum amount of reconnection attempts when trying to run a command
	RECONNECTION_ATTEMPTS = 5

	ssh: SSHClient

	ip: str
	port: int
	user: str
	password: str
	pkey_file: str

	# Directory where commands will be run
	cwd: str

	def __init__(self, ip: str, port: int, user: str, password: str, pkey_file: str):
		self.ip = ip
		self.port = port
		self.user = user
		self.password = password
		self.pkey_file = pkey_file

		self.cwd = ""

		self.ssh = paramiko.SSHClient()
		self.ssh.load_system_host_keys()
		self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

		# Stop Paramiko from printing exceptions to the console. We'll catch them and deal with them if required.
		# noinspection PyUnresolvedReferences
		paramiko.util.log_to_file(os.devnull)

	@classmethod
	def from_device(cls, device: Device):
		return cls(device.ip, device.port, device.username, device.password, device.pkey_file)

	def connect(self):
		"""
		Connects to the remote device using the options specified when instantiating the class
		"""

		if self.password != "":
			# Password auth
			self.ssh.connect(self.ip, self.port, self.user, self.password)
		elif self.pkey_file is not None:
			# Public key auth
			self.ssh.connect(self.ip, self.port, self.user, self.pkey_file)
		else:
			raise ValueError("No auth method specified")

	def get_cwd(self) -> str:
		"""
		Returns the current working directory
		"""
		return self.cwd

	def set_cwd(self, path: str):
		"""
		Change the current working directory. Commands will be run from the new directory.
		"""
		self.cwd = path

	def send_signal(self, signal_number: int, pid: int):
		"""
		Sends the specified signal to the specified PID
		:raises RemoteConnectionError If the signal cannot be sent due to a connection error
		"""
		self.exec_command_sync("kill -" + str(signal_number) + " " + str(pid))

	def exec_command_sync(self, command: str) -> StdStreams:
		"""
		Executes a command synchronously. Returns the opened streams.
		cwd: If not empty, change to the specified directory before running the command
		:raises RemoteConnectionError If the command fails to run due to a connection error
		"""
		self._check_reconnect()
		try:
			streams = StdStreams(self.ssh.exec_command(self._get_full_command(command)))
			streams.stdout.channel.recv_exit_status()  # Blocking call
		except (SSHException, paramiko.SSHException, NoValidConnectionsError, ConnectionResetError) as e:
			raise(RemoteConnectionError(e))
		return streams

	def exec_command_async(self, command: str) -> StdStreams:
		"""
		Executes a command asynchronously. Returns the opened streams.
		A virtual terminal is created when running the command, which allows performing some operations (like
		killing the terminal to end the remote-running process)
		cwd: If not empty, change to the specified directory before running the command
		:raises RemoteConnectionError If the command fails to run due to a connection error
		"""
		self._check_reconnect()
		try:
			return StdStreams(self.ssh.exec_command(self._get_full_command(command), get_pty=True))
		except (SSHException, paramiko.SSHException, NoValidConnectionsError, ConnectionResetError) as e:
			raise(RemoteConnectionError(e))

	def close(self):
		"""
		Closes this object and its underlying SSH connection
		"""
		self.ssh.close()

	def _check_reconnect(self):
		"""
		Checks if the SSH session is active and attempts to reconnect if it's not
		:raises RemoteConnectionError If the reconnection fails RECONNECTION_ATTEMPTS times in a row
		"""
		if not self.ssh.get_transport().active:
			attempts = self.RECONNECTION_ATTEMPTS
			done = False
			while not done:
				try:
					self.connect()
					done = True
				except (SSHException, paramiko.SSHException, socket.error, ConnectionError, TimeoutError) as e:
					attempts -= 1
					if attempts == 0:
						raise RemoteConnectionError(e)
					else:
						time.sleep(0.5)

	def _get_full_command(self, command: str) -> str:
		"""
		Returns the full command that needs to be run to execute the specified command on the current working directory
		"""
		if self.cwd == "":
			return command
		else:
			return "cd " + self.cwd + "; " + command
