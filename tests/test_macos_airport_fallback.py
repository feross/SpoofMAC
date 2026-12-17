import unittest
from unittest.mock import call, patch

from spoofmac.interface import MacSpoofer


class MacSpooferAirportFallbackTests(unittest.TestCase):
    def setUp(self):
        self.spoofer = MacSpoofer()

    @patch("spoofmac.interface.subprocess.check_call")
    @patch("spoofmac.interface.subprocess.call")
    @patch("spoofmac.interface.os.path.isfile", return_value=False)
    def test_wifi_uses_networksetup_when_airport_is_missing(
        self, isfile, call_command, check_call
    ):
        self.spoofer.set_interface_mac("en0", "02:00:00:00:00:01", "Wi-Fi")

        isfile.assert_called_once_with(MacSpoofer.PATH_TO_AIRPORT)
        call_command.assert_not_called()
        self.assertEqual(check_call.call_args_list, [
            call(["networksetup", "-setairportpower", "en0", "off"]),
            call(["ifconfig", "en0", "ether", "02:00:00:00:00:01"]),
            call(["networksetup", "-setairportpower", "en0", "on"]),
            call(["networksetup", "-detectnewhardware"]),
        ])

    @patch("spoofmac.interface.subprocess.check_call")
    @patch("spoofmac.interface.subprocess.call")
    @patch("spoofmac.interface.os.path.isfile", return_value=True)
    def test_existing_airport_keeps_legacy_behavior(
        self, isfile, call_command, check_call
    ):
        self.spoofer.set_interface_mac("en0", "02:00:00:00:00:01", "Wi-Fi")

        call_command.assert_called_once_with([
            "networksetup", "-setairportpower", "en0", "on"
        ])
        self.assertEqual(check_call.call_args_list, [
            call([MacSpoofer.PATH_TO_AIRPORT, "-z"]),
            call(["ifconfig", "en0", "ether", "02:00:00:00:00:01"]),
            call(["networksetup", "-detectnewhardware"]),
        ])

    @patch("spoofmac.interface.subprocess.check_call")
    @patch("spoofmac.interface.subprocess.call")
    @patch("spoofmac.interface.os.path.isfile", return_value=False)
    def test_non_wireless_interface_does_not_call_airport_or_toggle_wifi(
        self, isfile, call_command, check_call
    ):
        self.spoofer.set_interface_mac("en1", "02:00:00:00:00:01", "Ethernet")

        call_command.assert_not_called()
        self.assertEqual(check_call.call_args_list, [
            call(["ifconfig", "en1", "ether", "02:00:00:00:00:01"]),
            call(["networksetup", "-detectnewhardware"]),
        ])

    @patch("spoofmac.interface.subprocess.check_call")
    @patch("spoofmac.interface.subprocess.call")
    @patch("spoofmac.interface.os.path.isfile", return_value=False)
    def test_wifi_is_turned_back_on_if_mac_change_fails(
        self, isfile, call_command, check_call
    ):
        check_call.side_effect = [None, RuntimeError("ifconfig failed"), None]

        with self.assertRaisesRegex(RuntimeError, "ifconfig failed"):
            self.spoofer.set_interface_mac(
                "en0", "02:00:00:00:00:01", "Wi-Fi"
            )

        self.assertEqual(check_call.call_args_list, [
            call(["networksetup", "-setairportpower", "en0", "off"]),
            call(["ifconfig", "en0", "ether", "02:00:00:00:00:01"]),
            call(["networksetup", "-setairportpower", "en0", "on"]),
        ])


if __name__ == "__main__":
    unittest.main()
