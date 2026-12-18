# Philips Heater Integration for Home Assistant

[![Marketplace Default](https://img.shields.io/badge/Marketplace-Default-41BDF5?style=flat-square&logo=home-assistant&logoColor=white)](https://github.com/hacs/integration)
[![Latest Release](https://img.shields.io/github/v/release/mrverrall/philips-heater-coap?style=flat-square)](https://github.com/mrverrall/philips-heater-coap/releases/latest)
[![License](https://img.shields.io/github/license/mrverrall/philips-heater-coap?style=flat-square)](LICENSE)

A Home Assistant custom component for **Philips heaters** (CX3120, CX5120) that uses CoAP for direct local control. It communicates with the heater on your LAN and does not require the Philips cloud service or mobile app. Internet access is not required.

## About This Project

This integration focuses only on Philips heaters. It came about after debugging and patching an oscillation control issue with [philips-airpurifier-coap](https://github.com/kongo09/philips-airpurifier-coap) by [@kongo09](https://github.com/kongo09), which is a broader implementation for Philips CoAP devices.

**Credit**: Thanks to [@kongo09](https://github.com/kongo09) for the comprehensive multi-device implementation and to previous contributors in the lineage of Philips CoAP projects.

### Supporting the project

This integration is developed and maintained in my spare time. If you find it useful and would like to support its continued development, contributions towards test hardware are always appreciated.

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/mrverrall)

## Features

- 📡 **Automatic device discovery**: finds and tracks Philips heaters on your network automatically
- 🌡️ **Climate entity support**: Home Assistant climate integration with multiple HVAC modes
- 🎯 **Preset modes**: Low, High, Auto, Fan (plus Medium on CX3120)
- 🚀 **Boost button**: switch to Auto and set the target to the room temperature plus an offset
- 🔧 **Default heat preset option**: choose the preset used when switching to heat mode (useful for Matterbridge and other integrations that only support basic HVAC modes)
- 💫 **Oscillation control**: swing mode support
- 🔥 **Heating status sensors**: heating intensity, temperatures, and operating mode tracking
- ⚡ **CoAP observe updates**: push updates when device state changes
- 🔌 **Automatic reconnection** with exponential backoff

## Supported Devices

- Philips CX3120 Series 3000i Heater
- Philips CX5120 Series 5000i Heater

## Installation

### Marketplace (Recommended)

Find **Philips Heater** in Marketplace and install it, or use the button below.

[![Open this repository in Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mrverrall&repository=philips-heater-coap&category=integration)

### Manual Installation

1. Download the latest release from the [releases page](https://github.com/mrverrall/philips-heater-coap/releases)
2. Extract the files and copy the `custom_components/philips_heater_coap` folder to your Home Assistant `config/custom_components/` directory
3. Restart Home Assistant

## Configuration

### Adding your heater

If Home Assistant detects your heater on the network, you'll get a notification to add it. Just confirm and you're done. Allow a few minutes for discovery after powering on the heater.

If it doesn't appear automatically, go to **Settings** → **Devices & Services** → **Add Integration**, search for "Philips Heater", and enter either the heater's IP address or its MAC address (shown in the Philips app). IP changes are tracked automatically, so you don't need a static IP.

### Device settings

Once added, you can configure the heater via the entities on its device page in **Settings** → **Devices & Services**:

- **Default Heat Preset** chooses what a Heat request applies. It defaults to Low and can be set to Boost.
- **Show Boost in Climate Presets** adds Boost to the climate dropdown. Defaults to Off.
- **Boost Temperature Offset** sets how many degrees Boost adds to the room temperature (1–10°C).

Automations can call `climate.set_preset_mode` with `boost` or the legacy `auto_plus`.

## Requirements

- Home Assistant 2024.1.0 or newer
- Philips CX3120 or CX5120 heater on your local network
- Network access to the heater on CoAP port (5683/UDP)

## Usage

The integration provides these entities:

### Climate Entity
- **HVAC Modes**: Off, Heat, Auto, Fan Only
- **Preset Modes**: Low, High, Auto, Fan (plus Medium on CX3120)
- **Target Temperature**: Set when in Auto mode
- **Oscillation**: Enable/disable swing mode
- **Current Temperature**: Real-time room temperature

### Sensors
- **Temperature**: Current room temperature
- **Heating Intensity**: Shows current heating level (Not Heating, Low, High, Medium)
- **Heating Mode**: Current operating mode (Off, Low, High, Auto, Fan)
- **Target Temperature**: Configured target temperature (when applicable)
- **IP Address**: Current IP address of the device (diagnostic)
- **MAC Address**: Hardware MAC address, if captured at setup (diagnostic)

### Intentionally Omitted Features

Some controls available in the Philips app are deliberately not exposed because their firmware behaviour is ambiguous or inconsistent:

- **Native device timer**: its action depends on whether the heater is on or off when the timer is set, and cancellation behaviour differs between models. Use Home Assistant automations for scheduled power changes instead.
- **Philips Auto+ AI** runs in the heater firmware. Home Assistant reports the resulting heater state but cannot show when AI control is active or explain its adjustments. If Home Assistant is your primary controller, disable Auto+ AI in the Philips app.

## Community and discussion

For general discussion, feedback and sharing automations, join the [Home Assistant Community thread](https://community.home-assistant.io/t/philips-smart-heaters-cx3120-cx5120-local-control-via-coap/1038334).

### Contributing

This integration is independently maintained and does not currently accept external pull requests.

The integration relies on a reverse-engineered protocol, so changes often need testing on a physical heater. Simulated tests can verify which commands the integration sends, but they can't always predict how the heater will respond.

Bug reports, feature suggestions, diagnostic information and feedback from testing on your heater are always welcome through [GitHub Issues](https://github.com/mrverrall/philips-heater-coap/issues). Published issues also serve as the project's development roadmap.

## Troubleshooting

### Cannot Connect to Heater

1. Make sure the heater is on the same network as Home Assistant. If it's on a guest or IoT VLAN with client isolation enabled, CoAP traffic won't reach it
2. Check that UDP port 5683 is not blocked by your firewall
3. Make sure the heater is powered on and responsive
4. Try pinging the heater's IP from the Home Assistant host to rule out a network issue

### Debug Logging

Enable debug logging via the integration page.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **[@kongo09](https://github.com/kongo09)**: ongoing philips-airpurifier-coap maintenance and development
- **Previous contributors**: earlier work on Philips CoAP integrations

## Related Projects

- [philips-airpurifier-coap](https://github.com/kongo09/philips-airpurifier-coap): the full-featured integration supporting air purifiers, humidifiers, and heaters
- [aioairctrl](https://github.com/kongo09/aioairctrl): Python library for Philips air control devices

---

**Note**: This is an unofficial integration and is not affiliated with or endorsed by Philips.
