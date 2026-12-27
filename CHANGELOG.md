# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.4] - 2026-12-27

### Fixed
- A projector with both cable and Wi-Fi no longer gets stuck on the address it has stopped using. The integration keeps an address that still answers, and goes back to the previous one when the new one disappears (issue #8).

## [0.1.3] - 2026-12-04

### Added
- Diagnostics now record the outcome of the last switch-on: the result, how many seconds it took and the last error.

### Changed
- VisionMaster Max and Aetherion Max wake over Wi-Fi only, even when they run on Ethernet. The setup texts and the README now say to set up Wi-Fi once and enter the Wi-Fi MAC address.

### Fixed
- When the projector refuses a value for enhanced black level, motion enhancement, gamma or dynamic tone mapping (`ERR2`), the integration remembers it and the select no longer offers that value. *Forget learned locks* or a firmware change clears it.

## [0.1.2] - 2026-12-04

### Added
- Security code on models that use the standard PJLink sign-in (reported on the Aetherion Max): if the projector refuses the code, the integration tries the standard form once. The form that works is remembered and shown in diagnostics. Not yet confirmed on a real Aetherion.

### Fixed
- Home Assistant 2026.12: the integration failed to load, because Home Assistant removed the media player "standby" state. Standby now shows as off (the `power_state` attribute still says standby); the remote card still says "In standby". Works on older Home Assistant versions too.
- Switching off right after switching on: the projector can refuse standby (`ERR2`) while it starts. The integration now retries every 2 seconds for up to 30 seconds, then says so. Full power-off is never retried.
- Focus sheet: the arrows are now Up and Down, as the projector's focus menu asks. They were Left and Right.
- Zoom sheet: only Left and Right are shown, the keys the zoom menu uses. Up and Down did nothing.

## [0.1.1] - 2026-11-07

### Added
- Remote card, Picture tab: picture mode for what is playing, color temperature, aspect ratio with the anamorphic lens ratios, and scenes.
- Remote card, Advanced tab: laser level, enhanced black level, dynamic tone mapping, gamma, motion enhancement and the lens menus.
- Zoom, focus and lens shift open a sheet with only the keys that menu uses. Done closes the projector's menu.
- Scenes can now be created, edited and deleted on the Picture tab (admins). Tap a scene to apply it. Each scene is also a scene entity.
- Settings the projector locks for the current format are hidden on the card, with one line that names them.
- README: screenshots of every card tab, the settings window and a new device page.

### Changed
- Inputs 34 and 35 on the Aetherion Max are now called *DisplayPort* and *AV* instead of *Input 34* and *Input 35*. Automations that select them by the old name need the new one.

## [0.1.0] - 2026-11-06

The first complete version.

### Added
- Home Assistant can find the projector by itself and suggest it under *Discovered*. It checks that AWOL Link answers first, so other Android TV devices are not offered. A projector with AWOL Link switched off is suggested too when its name looks like a Valerion (for example *VisionMaster*). Home Assistant then asks you to switch AWOL Link on.
- *Add integration* searches the network and lists the projectors it finds. Entering the IP address by hand still works.
- Remote card, installed with the integration. Add it to a dashboard and pick the projector. Tabs: Remote (inputs, arrow keys, volume, hold to repeat), Status (signal, picture mode, laser, fans, temperatures) and Settings (setup tips, model, firmware). Picture and Advanced come in a later version. See [Remote card](README.md#remote-card).
- *Projector* page in the sidebar with the card full screen. Switch it off with **Show in sidebar** under the gear button.
- Groundwork for scenes (saved picture settings). Creating them comes with the Picture tab.

## [0.0.22] - 2026-11-05

### Fixed
- Inputs without a name of their own, such as *Input 34* on the Aetherion Max, can now be selected. Before, choosing one gave an error.

### Added
- README: ideas and example automations.
- README: install and removal steps for the Marketplace in Home Assistant 2026.11.

## [0.0.21] - 2026-11-05

### Added
- Optional instant updates. Home Assistant reads the projector as soon as its power or input changes, instead of at the next poll. Off by default. Switch it on with the settings (gear) button, and enter the address it shows under *Status Notification* on the projector. See [Instant updates](README.md#instant-updates-optional).
- With instant updates on: a *Last status notification* sensor shows that messages arrive, and the diagnostics download shows how many did.

## [0.0.20] - 2026-11-05

### Added
- A separate field for the Ethernet MAC address, in the first setup and under the settings (gear) button. Switching on sends Wake-on-LAN to every address you entered. A MAC address entered earlier now shows as the Wi-Fi address and keeps working. Move it to the Ethernet field if that is what it is.

## [0.0.19] - 2026-11-03

### Fixed
- Privacy: the diagnostics download could contain the projector's IP address inside an error message. It no longer does. The projector's name is now hidden as well. A file you downloaded earlier can still contain them.
- Security code: only the projector's own refusal counts as a wrong code. Before, any unexpected reply did. One report of a code being rejected is still open, and this may not solve it.

### Added
- Debug logging shows the projector's reply to the security code, but never the code.

## [0.0.18] - 2026-10-31

### Added
- *Reconfigure* in the projector's three-dot menu: change the IP address, port or security code without removing the projector.
- When the projector refuses the security code, Home Assistant asks for the new one (*Reauthentication required*). Before, the projector only stayed unavailable.
- The security code field hides what is typed.

### Fixed
- A projector that is slow to answer after the security code is treated as not answering, not as a wrong code.

## [0.0.17] - 2026-10-31

### Fixed
- 3D: a setting refused during a 3D film no longer shows as unavailable for 2D SDR films in the same picture mode. The projector reports 3D as SDR. If aspect ratio or motion enhancement stays greyed out with a 2D film, enable and press *Forget learned locks* once.

### Added
- 3D films (frame packing, for example MVC from Kodi) are recognized. Aspect ratio, motion enhancement and dynamic tone mapping show as unavailable during 3D (measured on a VisionMaster Pro2).
- *Video signal* shows 3D as `1920×1080p 24 Hz 3D` instead of `1920×2205p 24 Hz`.
- README: 3D column in the signal table, color temperature in SDR, a new device page screenshot.

## [0.0.16] - 2026-10-31

### Fixed
- *Send raw command*: an unknown class 3 code (for example `%3ZZZZ ?`) now returns `ERR1` at once instead of a timeout after 3 seconds.
- After a restart, picture settings show their value on the second poll. Before, a setting could stay *unknown* for up to a minute when *Picture mode* was disabled.
- No deprecation warning from Home Assistant 2026.10 when the device page is updated with the model and firmware.

### Added
- Tests for every entity, the coordinator, *Send raw command* and diagnostics, run in a test Home Assistant.
- Tests for the command line tool and UDP discovery. Test coverage is above 95% for the protocol library and for the Home Assistant code, and CI keeps it there.
- The log shows one line when the projector becomes unavailable (AWOL Link off or unreachable) and one when it is back.
- README: how to remove the integration, and how often values are read.

## [0.0.15] - 2026-10-31

### Added
- HLG: gamma and dynamic tone mapping show as unavailable as soon as HLG plays. The projector refuses both in every HLG picture mode (measured on a VisionMaster Pro2).
- README: HLG column in the signal table.

### Changed
- README: device page screenshot cropped.

## [0.0.14] - 2026-10-31

### Added
- HDR10+: gamma and dynamic tone mapping show as unavailable as soon as HDR10+ plays. The projector refuses both in HDR10+ (measured on a VisionMaster Pro2).
- README: HDR10+ column in the signal table.

### Changed
- Messages and README now say "another app that uses AWOL Link" instead of naming specific apps. The README explains that an app connecting during a poll only waits a moment.

## [0.0.13] - 2026-10-31

### Added
- Lens shift, zoom and focus menu buttons hide themselves on projectors without that menu. The first time the projector refuses a menu while it is on, Home Assistant remembers it, marks the button unavailable and hides it. *Forget learned locks* or a firmware update brings it back. Buttons you hid yourself are never touched.
- README: troubleshooting table with links to the fixes.

### Changed
- *Picture mode* and *Aspect ratio* moved to the Configuration section of the device page, next to the other picture settings. Names, entity IDs and history stay the same. Like the other Configuration entities, they no longer appear on the auto-generated Overview dashboard; add them to your own dashboard if you use them there.
- README: laser level, enhanced black level and color temperature results added to the signal table.

## [0.0.12] - 2026-10-31

### Added
- [Help test your projector](docs/help-test.md): tests for owners of models other than the VisionMaster Pro2, all done in Home Assistant, and a *Model test report* issue form.

### Changed
- *Gamma* is now a built-in lock for HDR10: it shows as unavailable in every HDR10 picture mode from the start. The projector refused gamma changes in all eight HDR10 picture modes on a VisionMaster Pro2. HLG and HDR10+ are not measured yet and are still learned.
- README: screenshots, and tables of which settings work with which signal and on which projector.

## [0.0.11] - 2026-10-31

### Changed
- The navigation key buttons (up, down, left, right, OK, return, menu, settings, home) are now enabled by default, ready for dashboards. When you update, the ones that were disabled by default are switched on once; any button you disabled yourself stays disabled. Home Assistant reloads the projector about 30 seconds after the first start, which is normal.

## [0.0.10] - 2026-10-30

### Added
- Settings (gear) button for each projector in Settings > Devices & services > Valerion. The MAC address for Wake-on-LAN can now be added, changed or removed after setup without deleting the projector. Entity names and history stay as they are.
- The diagnostics download shows whether a MAC address is set and the last Wake-on-LAN attempt.

### Changed
- Switching on sends the Wake-on-LAN packet both as a broadcast and straight to the projector's IP address, so it also reaches a projector on another network (VLAN). It is repeated every 6 seconds while Home Assistant waits for the projector to answer, because Wi-Fi in power-save mode can miss a single packet.
- The MAC address is no longer attached to the device in Home Assistant's device registry. The Android TV integrations register the same address, and Home Assistant would then try to merge the two devices.

## [0.0.9] - 2026-10-30

### Added
- Locked settings show as unavailable before you try them. The projector reports a value even for a setting it will not change (gamma reads 2.2 while Dolby Vision plays), so Home Assistant could not tell. Two sources now tell it:
  - Built-in locks, the same for every projector: *Dynamic tone mapping* is locked with SDR and Dolby Vision, *Gamma* with Dolby Vision.
  - Learned locks: when the projector refuses a change because the setting is locked, Home Assistant remembers it for that signal format and picture mode, also after a restart. Learned locks are forgotten after a firmware update.
- *Forget learned locks* button (Configuration, disabled by default) in case a setting was learned as locked by mistake.
- The diagnostics download lists the built-in and learned locks in effect.

## [0.0.8] - 2026-10-30

### Added
- *Video signal* sensor (resolution and refresh rate, for example 3840×2160p 24 Hz) and *HDR format* sensor (SDR, HDR10, HLG, HDR10+, Dolby Vision or no signal).
- Diagnostic sensors for *Audio format*, *Color depth*, *Color format*, *Color primaries* and *LED status*.
- One *Fan* and one *Temperature* sensor for each fan and temperature sensor the projector reports. They are added automatically the first time the projector reports a value, so each model gets its own number of sensors.
- *Problem* binary sensor: on when the LED status reports overtemperature, a fan error or another fault.
- The diagnostics download shows the decoded signal information.

## [0.0.7] - 2026-10-30

### Added
- *Aspect ratio* select: Auto, 4:3, Zoom, 16:9, 21:9, 32:9 and four anamorphic ratios. The projector accepts a change only while an HDMI signal is playing. Setting the aspect ratio is not in AWOL's official command list, but it was tested on the VisionMaster Pro2 and the VisionMaster Max.

### Changed
- Clearer error messages when the projector refuses a motion enhancement mode it does not offer (for example *Film* on the VisionMaster Pro2), an aspect ratio change without a signal, or a lens shift, zoom or focus menu its model does not support.

## [0.0.6] - 2026-10-30

### Added
- *Picture mode* select. The list of modes follows the current signal (SDR, HDR10, HDR10+, Dolby Vision) and is read again when the format changes.
- Selects for *Gamma*, *Dynamic tone mapping*, *Color temperature*, *Enhanced black level* and *Motion enhancement* (in the device's Configuration section).
- *Laser level* slider (0-10).
- Clear error messages when a setting is locked for the current signal, and when Warm 1 / Warm 2 is refused because the menu language is not English (US).

### Fixed
- A setting that is locked for the current signal now stays unavailable between polls instead of switching between unavailable and unknown.

## [0.0.5] - 2026-10-29

### Added
- *Remote* entity: send the projector's remote keys by name (`up`, `down`, `left`, `right`, `ok`, `return`, `menu`, `settings`, `home`, `volume_up`, `volume_down`, `lens_shift`, `zoom`, `focus`) with `remote.send_command`, including repeats and delays.
- Buttons for the lens shift, zoom and focus menus, plus one button per navigation key (disabled by default).
- *Send raw command* action (`valerion.send_raw_command`): sends one AWOL Link command line and returns the projector's reply.

### Changed
- When the projector rejects a command, the error message shows the full command line that was sent.

## [0.0.4] - 2026-10-29

### Changed
- Home Assistant now shows the official AWOL Valerion icon and logo (light and dark theme) instead of a generic projector icon.

## [0.0.3] - 2026-10-29

### Fixed
- The device page now shows the projector model and firmware even when Home Assistant started while the projector was in standby. The identity is read whenever the projector answers, also in standby, and the device page is corrected when it changes.
- The firmware version shows only the version itself (for example V02.01.00E.Q0718), without the extra fields that change between on and standby.

### Changed
- Setup texts: the projector can be on or in standby during setup, it does not need to be switched on.

## [0.0.2] - 2026-10-29

### Added
- *AWOL Link status* diagnostic sensor: answering, silent, refused or unreachable. Its history shows how deeply the projector sleeps in standby.
- Setup tells you when AWOL Link is switched off on the projector (connection refused) instead of a generic connection error.

### Changed
- The media player shows on, standby or off instead of only on or off.

## [0.0.1] - 2026-10-29

### Added
- AWOL Link protocol library with a command line tool for testing against a real projector.
- Setup through the Home Assistant UI, media player entity (power, input, volume, mute) and diagnostics.
