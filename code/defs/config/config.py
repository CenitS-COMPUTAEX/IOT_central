import xml.etree.ElementTree as ElementTree
from typing import List

from defs.config.action import Action
from defs.config.device import Device
from defs.config.device_list import DeviceList
from defs.exceptions import ConfigurationError

# Config file location
CONFIG_FILE = "Config.xml"

# Singleton instance
_instance = None


class Config:
	"""
	Class that contains user-specified configuration data for the program. The config is stored in an XML file.
	This class works as a singleton.
	"""

	devices: DeviceList
	actions: List[Action]
	remote_background_update_delay: int
	log_folder: str
	stop_timeout: int

	def __init__(self):
		"""
		Creates a new instance by reading the config file
		"""
		root = ElementTree.parse(CONFIG_FILE).getroot()

		devices_element = root.find("Devices")
		self.devices = DeviceList()
		for device_element in devices_element.findall("Device"):
			try:
				self.devices.add(Device.from_xml_element(device_element))
			except ValueError:
				_id = device_element.find("ID").text
				raise ConfigurationError("Duplicate device ID \"" + _id + "\". Device IDs must be unique.")

		actions_element = root.find("Actions")
		self.actions = []
		for action_element in actions_element.findall("Action"):
			self.actions.append(Action.from_xml_element(action_element, self.devices))

		self.remote_background_update_delay = int(root.find("RemoteBackgroundUpdateDelay").text)
		self.log_folder = root.find("LogFolder").text
		self.stop_timeout = int(root.find("StopTimeout").text)

	@classmethod
	def get(cls):
		"""
		Returns an instance of this class. The instance will always be unique: once instantiated, no more copies
		will be created.
		"""

		global _instance
		if _instance is None:
			_instance = cls()
		return _instance
