from xml.etree.ElementTree import Element

from defs.config.device import Device
from defs.config.device_list import DeviceList
from defs.enums import ExecutionType
from defs.exceptions import ConfigurationError


class Action:
	"""
	Represents an action to perform on a device
	"""

	name: str
	execution_type: ExecutionType
	# None if execution_type is LOCAL
	remote_device: Device | None
	cmd: str
	cwd: str
	log: bool
	remote_background_update: bool
	simplified_ps: bool

	def __init__(self, name: str, execution_type: ExecutionType, remote_device: Device | None, cmd: str,
		cwd: str, log: bool, remote_background_update: bool, simplified_ps: bool):
		self.name = name
		self.execution_type = execution_type
		self.remote_device = remote_device
		self.cmd = cmd
		self.cwd = cwd
		self.log = log
		self.remote_background_update = remote_background_update
		self.simplified_ps = simplified_ps
		self.remote_device = remote_device

	@classmethod
	def from_xml_element(cls, element: Element, device_list: DeviceList):
		name = element.find("Name").text
		execution_type = ExecutionType.from_str(element.find("ExecutionType").text.upper())

		remote_device_element = element.find("RemoteDevice")
		if remote_device_element is not None:
			remote_device_id = remote_device_element.text
			remote_device = device_list.get(remote_device_id)
			if remote_device is None:
				raise ConfigurationError("Remote device \"" + remote_device_id + "\" set for action \"" + name +
					"\" was not defined on the <Devices> section of the configuration.")
		else:
			if execution_type != ExecutionType.LOCAL:
				raise ConfigurationError("Action \"" + name + "\" has remote execution type, so a remote device must be "
					"specified for it.")
			remote_device = None

		cmd = element.find("Cmd").text
		cwd = element.find("Cwd").text
		if cwd is None:
			cwd = ""
		log = element.find("Log").text.lower() == "true"

		remote_background_update_element = element.find("RemoteBackgroundUpdate")
		if remote_background_update_element is None:
			remote_background_update = True
		else:
			remote_background_update = remote_background_update_element.text.lower() == "true"

		simplified_ps_element = element.find("SimplifiedPs")
		if simplified_ps_element is None:
			simplified_ps = False
		else:
			simplified_ps = simplified_ps_element.text.lower() == "true"

		return cls(name, execution_type, remote_device, cmd, cwd, log, remote_background_update, simplified_ps)
