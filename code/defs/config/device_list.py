from typing import Dict, Optional

from defs.config.device import Device


class DeviceList:
	"""
	Used to store a list of devices obtained from the config and retrieve them by their ID.
	This class also ensures that device IDs are unique.
	"""

	# Maps device IDs to Device instances
	devices: Dict[str, Device]

	def __init__(self):
		self.devices = {}

	def add(self, device: Device):
		"""
		Adds a new device to the list. If the ID of the device is already present in the list,
		raises ValueError instead.
		"""
		if device.id in self.devices:
			raise ValueError("Duplicate device ID")
		else:
			self.devices[device.id] = device

	def get(self, device_id: str) -> Optional[Device]:
		"""
		Given a device ID, returns the device associated to that ID, or None if it's not present.
		"""
		try:
			return self.devices[device_id]
		except KeyError:
			return None

	def is_present(self, device_id: str) -> bool:
		"""
		Returns true if a device with the specified ID is present in the list, or false if it's not.
		"""
		return self.get(device_id) is not None

	def __iter__(self):
		"""
		Returns each of the devices in the list
		"""
		yield from self.devices.values()
