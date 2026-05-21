import sys

from defs.config.config import Config as Cfg
from defs.connection_test.connection_result import ConnectionResultStatus
from defs.connection_test.connection_test import ConnectionTest
from defs.runners.main_runner import MainRunner


def main():
	args = sys.argv

	# Parse flags
	if "--help" in args:
		print_help()
	else:
		connection_test = False
		continue_run = False
		if "-t" in args:
			connection_test = True
			args.remove("-t")
		if "-c" in args:
			continue_run = True
			args.remove("-c")

		if len(args) == 1:
			if connection_test:
				run_connection_test()
			else:
				MainRunner().run(continue_run)
		else:
			print_help()


def run_connection_test():
	connection_test = ConnectionTest(Cfg.get().devices)

	print("Starting connection test...")
	test_result = connection_test.test()
	print("Connection test results:")
	success_count = 0
	for device, result in test_result.items():
		device_id = device.id
		if result.status == ConnectionResultStatus.SUCCESS:
			success_count += 1
		print("Device \"" + device_id + "\", result: " + str(result))
	print("Total: " + str(success_count) + "/" + str(len(test_result)) + " device connections successful")


def print_help():
	print("Flags:\n"
		"--help: Prints this help\n"
		"-t: Test if it's possible to connect to all the remote devices successfully. No actions will be run.\n"
		"-c: Continue a previously interrupted run. Log files will not be cleared, new lines will be appended to "
		"existing files instead.")


if __name__ == '__main__':
	main()
