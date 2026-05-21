import socket
from concurrent.futures import ThreadPoolExecutor, Future, as_completed
from typing import Dict

import paramiko
from paramiko.ssh_exception import SSHException, NoValidConnectionsError, AuthenticationException

from defs.config.device import Device
from defs.config.device_list import DeviceList
from defs.connection_test.connection_result import ConnectionResult, ConnectionResultStatus
from defs.remote.remote import Remote


class ConnectionTest:
	"""
	Class used to perform connection tests against a list of remote devices
	"""

	devices: DeviceList

	def __init__(self, devices: DeviceList):
		self.devices = devices

	def test(self) -> Dict[Device, ConnectionResult]:
		"""
		Attempts to connect to each of the devices specified when the class was created. Returns a dict that maps
		devices to a ConnectionResult instance that indicates if the connection was successful or not.
		"""
		res: Dict[Device, ConnectionResult] = {}

		with ThreadPoolExecutor() as executor:
			# Maps Future instances to their associated device, so it can be retrieved later.
			futures: Dict[Future, Device] = {}
			for device in self.devices:
				futures[executor.submit(self._test_single_device, device)] = device
			for future in as_completed(futures):
				future_exception = future.exception()
				if future_exception is None:
					device = futures[future]
					res[device] = future.result()
				else:
					raise future_exception

		return res

	def _test_single_device(self, device: Device) -> ConnectionResult:
		remote = Remote.from_device(device)
		try:
			remote.connect()
			return ConnectionResult(ConnectionResultStatus.SUCCESS)
		except AuthenticationException as e:
			return ConnectionResult(ConnectionResultStatus.AUTH_ERROR, e)
		except TimeoutError:
			return ConnectionResult(ConnectionResultStatus.TIMEOUT)
		except (SSHException, paramiko.SSHException, NoValidConnectionsError, ConnectionResetError, socket.error) as e:
			return ConnectionResult(ConnectionResultStatus.CONNECTION_ERROR, e)
		except OSError as e:
			return ConnectionResult(ConnectionResultStatus.UNKNOWN_ERROR, e)
		finally:
			remote.close()
