from xml.etree.ElementTree import Element


class Device:
	id: str
	ip: str
	port: int
	username: str
	password: str
	pkey_file: str

	def __init__(self, _id: str, ip: str, port: int, username: str, password: str, pkey_file: str):
		self.id = _id
		self.ip = ip
		self.port = port
		self.username = username
		self.password = password
		self.pkey_file = pkey_file

	@classmethod
	def from_xml_element(cls, element: Element):
		_id = element.find("ID").text
		ip = element.find("IP").text
		port_str = element.find("Port").text
		if port_str is None:
			port = 22
		else:
			port = int(port_str)
		username = element.find("Username").text
		password = element.find("Password").text
		if username is None:
			username = ""
		if password is None:
			password = ""
		pkey_file = element.find("PKeyFile").text

		return cls(_id, ip, port, username, password, pkey_file)
