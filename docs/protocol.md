# AWOL Link protocol notes

This file collects what the official command list says and what real
projectors actually do. The official list is the
[AWOL Link article](https://support.valerion.com/hc/en-us/articles/17088458288143-What-is-AWOL-Link)
and its linked spreadsheet. Observations marked **observed** were measured on
real hardware with the model and firmware noted; everything else is still
to be confirmed.

## Transport

- TCP port 4352, one line per message, terminated by `\r` (carriage return).
- Greeting on connect: `PJLINK 0` (no security code) or `PJLINK 1 <random>`.
- Security code: reply with `md5(code + random)` as 32 lowercase hex digits on
  its own line, then expect `PJLINK 1 OK`. `PJLINK ERRA` means refused, and the
  projector then closes the connection (seen on a VisionMaster Pro2, firmware
  V02.01.00E.Q0718, 2026-11-05). Other replies are logged at debug level, none
  seen yet. The VisionMaster Pro2 does not accept standard PJLink.
- Fallback, from the PJLink specification and AWOL's Aetherion sheet, seen
  working on an Aetherion Max (user report, 2026-12-21): on `PJLINK ERRA` the client opens a new
  connection and sends `md5(random + code)` directly in front of
  `%1POWR ?`, with no `PJLINK 1 OK` step. The form that worked is tried first
  next time; diagnostics show it as `auth_form`. The sheet's example (code
  `AWOLLink`, random `56bb589c`) gives `228be001bff43f7c6ab43b31d15337e2`;
  the sheet prints `...12` at the end, apparently a typo (found by Michael
  Konieczki, 2026-12-03).
- One control session at a time. A second TCP connection is accepted but
  never greeted until the first one closes.
- Standby comes in (at least) two depths. In *light standby* the projector
  still greets and answers queries with `%1POWR=0`. In *deep standby*,
  reported by the VMote author, it accepts TCP connections but never sends
  the greeting, and power-on needs Wake-on-LAN. On a VisionMaster Pro2
  (firmware V02.01.00E.Q0718, 2026-10-29) both a power-off from the Android
  TV side and an IR remote power-off gave light standby; it was still
  answering 70 minutes and 10 minutes later respectively. A Home Assistant
  history from 2026-10-29 to 2026-11-03 shows it answering through every
  standby, the longest 14 hours 51 minutes. Longer than a day is not measured. In light standby `%1POWR 1` switches the
  projector on without Wake-on-LAN (verified from Home Assistant without a
  MAC address, 2026-10-29). The integration's *AWOL Link status* sensor
  records which depth the projector is in over time.
- UDP port 4352 is used for discovery (`%2SRCH` answered by `%2ACKN=...`).
  The official sheet leaves the `%2ACKN` value empty. Unlike standard PJLink
  class 2 it is NOT the MAC address but the projector's network name: a
  unicast `%2SRCH` to a VisionMaster Pro2 (on, firmware V02.01.00E.Q0718,
  over the VPN from another subnet, 2026-10-30) returned
  `%2ACKN=VisionMaster Pro2 x GoogleTV2891`. So the MAC address for
  Wake-on-LAN cannot be read over AWOL Link and must be entered by the user.

## Command format

`%<class><CODE> <value>` to set, `%<class><CODE> ?` to query. Replies are
`%<class><CODE>=OK`, `%<class><CODE>=<value>` or `%<class><CODE>=ERRn`.

| Error | Meaning |
| --- | --- |
| ERR1 | Undefined command, or feature not installed (only documented for `%2SVOL`: no speaker) |
| ERR2 | Invalid parameter |
| ERR3 | Command not available right now (for example gamma presets while an HDR signal is playing) |
| ERR4 | Projector malfunction |
| ERRA | Authentication failed |

An unknown class 3 query is answered with the `?` inside the header:
`%3ZZZZ ?` gets `%3ZZZZ?=ERR1` (Pro2, V02.01.00E.Q0718, 2026-10-31).
Unknown class 1 and 2 queries get the normal `%1ZZZZ=ERR1`.

## Commands

See `custom_components/valerion/lib/protocol.py` for the full list and
`models.py` for the value tables. Points worth knowing:

- `%1POWR`: `0` standby, `1` on, `2` off. This differs from standard PJLink.
  The VisionMaster Pro2 (firmware V02.01.00E.Q0718) refuses `%1POWR 2`
  with `ERR2` (2026-10-31), so it has no full off over AWOL Link.
  `%1POWR 0` was refused with `ERR2` right after power-on (2026-12-02); the
  cause is not proven (warm-up is the guess). The integration retries it.
- `%1AVMT`: `21` mute, `20` unmute. Audio only; the picture cannot be blanked.
- `%3PICL ?` lists the picture modes valid for the current signal; `%3PICT`
  sets one by its exact name (`HDR Theater`, `PC/Game`, `FILMMAKER MODE`).
- Aetherion Max (user report, 2026-12-21): `%3ENBL ?` answers `4` when the
  projector menu shows enhanced black level "on" and `0` for "off". `4` is not
  in the official list (`0`..`3`). `%3VOLM ?` matches the on-screen volume on
  the speaker and answers `ERR3` when a receiver is the output.
- `%3GAMA`: `0`..`3` can be set (2.0, 2.2, 2.4, BT1886); `4` (SMPTE 2084)
  and `5` (HLG) only appear in HDR replies.
- `%3MOTN`: the command sheet and the response sheet disagree; the response
  sheet (`0` Off, `1` Custom, `2` Film, `3` Clear, `4` Standard, `5` Smooth)
  is used here. The VisionMaster Pro2 refuses `2` (Film) with `ERR2`
  in every format tested (see below).
- `%3ASPR` is query-only in the official list, but setting it works on the
  VisionMaster Max and the VisionMaster Pro2 while an HDMI signal is playing
  (see below).
- `%3LSMN ?`, `%3ZMMN ?`, `%3FCMN ?` are actions written as queries: they
  open the lens-shift, zoom and focus menus on screen and reply `OK`.

## Observed: VisionMaster Pro2, firmware V02.01.00E.Q0718 (2026-10-29)

Measured over Wi-Fi with no security code, the projector on and showing the
home screen (no HDMI signal). All documented queries were sent in one session.

- **Enabling:** only the switch on *All Settings > Inputs > External Inputs >
  AWOL Link* is needed. *Network IP Control Port* on the same menu can stay
  off. With AWOL Link off, the projector refuses every TCP connection
  ("connection refused") but still answers ping.
- **Greeting:** `PJLINK 0 ` with a trailing space.
- **Timing:** replies arrive in 0.04 to 0.15 s; 30 queries in one session
  worked without pauses.
- **Separators:** multi-value replies are separated by single spaces;
  only `%3PICL` uses commas.

| Query | Reply | Notes |
| --- | --- | --- |
| `%1POWR ?` | `1` | On |
| `%1INPT ?`, `%2INPT ?` | `30` | Home screen |
| `%1INST ?`, `%2INST ?` | `30 31 32 33` | Home, HDMI 1 to 3 |
| `%1NAME ?` | `VisionMaster` | |
| `%1INF1 ?` | `AWOL VISION` | |
| `%1INF2 ?` | `VisionMaster Pro2` | |
| `%1INFO ?` | `Elgant Grey` | Body colour, spelled this way by the firmware |
| `%1CLSS ?` | `2` | |
| `%2SVER ?` | `V02.01.00E.Q0718 83 OEM01.0.0.0` | Firmware, then two unexplained fields |
| `%2INNM ?` | `ERR2` | Not usable as a plain query |
| `%2IRES ?` | `0 x 0` | No signal |
| `%2RRES ?` | `3840 x 2160` | |
| `%2ERST ?` | `ERR1` | Not supported on this firmware |
| `%3VOLM ?` | `95` | |
| `%3PICL ?` | `Vivid,Standard,Sports,Energy Saving,Theater,FILMMAKER MODE` | SDR list; no `PC/Game` on the home screen |
| `%3PICT ?` | `FILMMAKER MODE` | |
| `%3LASL ?` | `10` | |
| `%3ENBL ?` | `3` | |
| `%3MOTN ?` | `0` | |
| `%3GAMA ?` | `1` | |
| `%3DYTM ?` | `0` | Answered, not ERR3, although no HDR10 signal was present |
| `%3CLTP ?` | `2` | |
| `%3ASPR ?` | `3` | |
| `%3SINF ?` | `0*0p@0Hz 0 255 3 0 0` | No signal (home screen). See [Signal information codes](#signal-information-codes-3sinf) |
| `%3FANS ?` | `1770 1710 0 0 0 0 0` | Seven fan slots, two in use |
| `%3TEMP ?` | `33 48 0 0 0 0 0 0` | Eight sensor slots, two in use |
| `%3LEDS ?` | `0` | Normal |

### Security code (same projector, 2026-11-05)

- **Setting a code:** it only took effect after switching AWOL Link off, entering
  the code and switching AWOL Link on again.
- **Greeting with a code:** `PJLINK 1 <random>`, with 8 random characters.
- **Removing the code:** clear the field. The greeting goes back to `PJLINK 0 `.
- **In Home Assistant:** the reauthentication form appeared by itself, a wrong code
  was rejected and the right code was accepted.

### Status Notification (same projector, 2026-11-05)

Enter an IPv4 address under *AWOL Link > Status Notification* and the projector
sends messages to it. They are UDP datagrams to port 4352 from a random source
port. They carry no authentication, even with a security code set.

| Event | Message |
| --- | --- |
| AWOL Link switched on | `%2LKUP=<network name>` |
| Input changed | `%2INPT=31`, `%2INPT=30` |
| Standby | `%2POWR=0` |
| Power on | `%2POWR=1` |

- Volume up and down sent nothing, with sound going through an AV receiver.
- Only one address can be entered.
- Once set, the field does not save empty. Entering `127.0.0.1` stops the messages
  reaching the network.
- Not tested: signal changes, projector speakers, other models.
- The integration can use these messages as a signal to poll, as an option. It never takes the state from a message, because anyone on the network could send one.

### In light standby (same projector, 2026-10-29)

A full survey with the projector in light standby (`%1POWR=0`, hours after
a power-off) answered every query, with the same timing. Differences from
the table above: `%3VOLM=0`, `%2SVER=V02.01.00E.Q0718 00 OEM01.0.0.0`
(second field `00` instead of `83`), `%3FANS=1800 1800 0 0 0 0 0`
(fans keep running) and `%3TEMP=35 45 0 0 0 0 0 0`. Identity queries
(`INF1`, `INF2`, `NAME`, `SVER`, `INST`) can therefore be read in light
standby.

## Observed with HDMI signals: VisionMaster Pro2, firmware V02.01.00E.Q0718 (2026-10-30)

Measured with SDR, HDR10 and Dolby Vision files played from a media player
on an HDMI input, through the integration's *Send raw command* action and
`scripts/awollink.py raw`. Every setting was put back afterwards.

| Signal | `%3SINF ?` | `%3PICL ?` |
| --- | --- | --- |
| SDR 1080p 24 Hz | `1920*1080p@24Hz 0 3 1 0 0` | `Vivid,Standard,Sports,Energy Saving,PC/Game,Theater,FILMMAKER MODE` |
| HDR10 4K 24 Hz | `3840*2160p@24Hz 0 3 1 1 2` | `HDR Vivid,HDR Standard,HDR Sports,HDR Energy Saving,HDR Game,HDR Theater,FILMMAKER MODE,IMAX Mode` |
| Dolby Vision 4K 24 Hz | `3840*2160p@24Hz 0 1 3 4 0` | `Dolby Vision Bright,Dolby Vision Dark,Dolby Vision Custom` |
| Dolby Vision 4K 60 Hz | `3840*2160p@60Hz 0 1 3 4 2` | same as 4K 24 Hz |

| Set command | SDR | HDR10 | Dolby Vision |
| --- | --- | --- | --- |
| `%3GAMA 0`..`3` | `OK`, read back | `ERR3` | `ERR3` |
| `%3GAMA 4` | `ERR3` | not tried | not tried |
| `%3DYTM 1`, `2` | `ERR3` | `OK`, read back | `ERR3` |
| `%3MOTN 0`, `1`, `3`, `4`, `5` | `OK` | `OK` | `OK` |
| `%3MOTN 2` | `ERR2` | `ERR2` | `ERR2` |
| `%3ASPR 0`..`9` | `OK`, each read back | `4` and `3`: `OK` | `4` and `3`: `OK`, the picture changed to 21:9 and back |
| `%3LASL` | `OK` | `OK`, read back | `OK` |
| `%3ENBL` | `OK` | `OK` | `OK`, read back |
| `%3CLTP` | `OK` | `OK` | `OK` |

- **A locked setting can still be read.** `%3GAMA ?` answers `1` (2.2) in
  Dolby Vision although gamma cannot be set there, and `4` (SMPTE 2084) in
  HDR10. `%3DYTM ?` answers in every format. Only a set command shows
  whether a setting is locked. Gamma is locked in HDR10 in every picture
  mode: *FILMMAKER MODE* (2026-10-30), then all eight HDR10 modes on
  2026-10-31 from the integration's gamma select (*HDR Theater* switched
  gamma to SMPTE 2084 by itself). Colour temperature, enhanced black level
  and dynamic tone mapping changes worked in HDR10 the same day.
  The integration builds in the locks measured here that also match
  AWOL's rule (dynamic tone mapping locked with SDR and Dolby Vision since
  v0.0.9, gamma with Dolby Vision since v0.0.9 and with HDR10 since
  v0.0.12, gamma and dynamic tone mapping with HDR10+ since v0.0.14 and
  with HLG since v0.0.15; `lib/locks.py`) and learns any other `ERR3` on a
  set per signal format and picture mode.
- **HDR10+ (Pro2, V02.01.00E.Q0718, 2026-10-31):** `%3SINF` reported HDR
  format `3` (HDR10+), BT.2020, 12-bit YUV 4:2:2 at 3840x2160p 60 Hz.
  Picture modes: HDR10+ Vivid, HDR10+ Game, HDR10+ Standard, HDR10+ Theater
  (no FILMMAKER MODE). Gamma (stays SMPTE 2084) and dynamic tone mapping
  were refused with `ERR3` in HDR10+ Theater and HDR10+ Game; colour
  temperature, enhanced black level, laser level and motion enhancement
  changes worked.
- **HLG (Pro2, V02.01.00E.Q0718, 2026-10-31):** a 4K HEVC Main 10 HLG
  file played from Kodi. `%3SINF` reported HDR format `2` (HLG), 12-bit
  YUV 4:2:2 at 3840x2160p 60 Hz, and colour primaries BT.709 although the
  file is tagged BT.2020. Picture modes: the HDR10 list (HDR Vivid, HDR
  Standard, HDR Sports, HDR Energy Saving, HDR Game, HDR Theater,
  FILMMAKER MODE, IMAX Mode). Gamma (reads 2.2) and dynamic tone mapping
  were refused with `ERR3` in every HLG picture mode; colour temperature,
  enhanced black level, laser level and motion enhancement changes worked
  (`%3MOTN 2`, Film, refused with `ERR2` as in every format).
- **SDR colour temperature and black level (Pro2, V02.01.00E.Q0718,
  2026-10-31):** colour temperature changes work with SDR. Enhanced black
  level changes work in every picture mode of every format, FILMMAKER MODE
  included (Dolby Vision has no FILMMAKER MODE).
- **3D, frame packing (Pro2, V02.01.00E.Q0718, 2026-10-31):** an MVC 3D
  film played from Kodi. `%3SINF` = `1920*2205p@24Hz 0 3 1 0 0` (SDR,
  12-bit YUV 4:2:2, BT.709), `%2IRES` = `1920 x 2205`, `%2RRES` =
  `3840 x 2160`. 2205 lines is HDMI frame packing: two 1080-line pictures
  with a 45-line gap. Nothing else marks 3D, so the HDR format reads SDR.
  `%3PICL` = the SDR list. Sets with the current value: `%3ASPR 3`,
  `%3MOTN 0` and `%3DYTM 0` refused with `ERR3`; `%3CLTP 2`, `%3ENBL 3`,
  `%3GAMA 1` and `%3LASL 10` answered `OK`. Hattan's tests from Home
  Assistant the same day agree: motion enhancement and aspect ratio
  blocked, everything else working.
  Later the same day, with real changes in FILMMAKER MODE: `%3GAMA 2`
  (2.4) and back to `1` (2.2) answered `OK` and read back; `%3CLTP` and
  `%3ENBL` changes answered `OK`. Gamma is not locked in 3D. One earlier
  gamma change during 3D (integration v0.0.15) was refused, cause unknown
  (possibly sent while the projector switched to 3D). An aspect ratio of
  21:9 set before a 3D film was back at 16:9 for the next 2D film: the
  projector resets it.
- **Aspect ratio:** without a signal the first Pro2 try (`%3ASPR 4`) replied
  `ERR2`, as reported for the Max.
- **Aspect ratio with HDR10+ and HLG (Pro2, V02.01.00E.Q0718,
  2026-10-31):** Hattan changed the aspect ratio from Home Assistant while
  each format played; both accepted the change. The HDR10+ film started in
  21:9, a value set earlier for another film, so the projector may keep
  the aspect ratio per format or picture mode (not measured).
- **Lens shift:** `%3LSMN ?` replied `ERR3` while playing Dolby Vision. The
  Pro2 most likely has no motorised lens shift; `%3ZMMN ?` opened the zoom
  menu (2026-10-29). `%3FCMN` from the *Focus menu* button returned no
  error (2026-10-31); Hattan confirmed the focus menu works (2026-10-31).
  The focus menu is adjusted with Up and Down, not Left and Right: its
  on-screen hint shows an up/down key "to adjust" and Back "to exit"
  (Hattan, 2026-11-25). The zoom menu uses Left and Right only; Up and
  Down do nothing there (Hattan, 2026-11-25).

## Signal information codes (`%3SINF`)

The meaning of the six `%3SINF` fields is not in the official command list.
AWOL support sent this table to Michael Konieczki (VMote), who passed it on
on 2026-10-29. It matches every reply recorded on the Pro2 above (for
example SDR = PCM, 12-bit, YUV 4:2:2, SDR, BT.709; Dolby Vision = 8-bit RGB,
which is how Dolby Vision is carried over HDMI). The integration decodes the
fields with this table since v0.0.8.

Fields, in order: video timing (`3840*2160p@24Hz`), audio format, colour
depth, colour format, HDR format, colour primaries. `255` means unavailable
in every field.

| Field | Codes |
| --- | --- |
| Audio format | 0 PCM, 1 AAC, 2 HE-AAC, 3 Dolby Audio, 4 Dolby Atmos, 5 DTS, 6 DTS-HD, 7 DTS:X, 8 MP3, 9 FLAC, 10 WMA, 11 MPEG, 12 Other, 13 Multi |
| Colour depth | 0 6-bit, 1 8-bit, 2 10-bit, 3 12-bit, 4 16-bit |
| Colour format | 0 YUV 4:2:0, 1 YUV 4:2:2, 2 YUV 4:4:4, 3 RGB |
| HDR format | 0 SDR, 1 HDR10, 2 HLG, 3 HDR10+, 4 Dolby Vision |
| Colour primaries | 0 BT.709, 1 DCI-P3, 2 BT.2020 |

- **No signal:** AWOL says the whole reply is then `255`; the Pro2 on the
  home screen replied `0*0p@0Hz 0 255 3 0 0` instead. Both count as "no
  signal", and the other fields are ignored then (they claim PCM, RGB, SDR).
- **Audio 13 "Multi"** means the media has several audio tracks, not
  multichannel sound. Dolby TrueHD Atmos usually shows as 3 (Dolby Audio),
  not 4, because the projector cannot decode it.
- **Fans and temperatures:** `%3FANS` and `%3TEMP` report fixed slots (7 and
  8 on the Pro2) and fill only those in use (2 each on the Pro2). The
  temperature unit is not documented; 33 to 48 only makes sense as degrees
  Celsius.

## Reported: VisionMaster Max (Michael Konieczki, 2026-10-29)

Measured by Michael Konieczki on his VisionMaster Max (firmware not stated).
Not yet confirmed on the Pro2.

- **Film motion enhancement:** works. With Dolby Vision playing (Dolby Vision
  Dark, 4K 25 Hz) `%3MOTN 2` returned `OK` and read back `2`. The Pro2 refuses
  the same command with `ERR2`, so this depends on the model or firmware.
- **Gamma:** the presets only work with SDR. With HDR10 (HDR Theater only)
  gamma reads `4` (ST2084) and the projector's menu offers only gamma
  calibration. With HLG, HDR10+ and Dolby Vision, setting gamma returns `ERR3`.
  Queries still answer when a setting is locked: in Dolby Vision gamma reads
  2.2, so the value does not show the lock.
- **Standby:** after `%1POWR 0` the projector leaves the network within
  about 20 seconds (no greeting, no replies); light standby as on the Pro2
  was never seen. Wake-on-Wi-Fi shortly afterwards works every time, and the
  projector answers again after about 2 seconds.
- **Long standby:** after more than 24 hours it sometimes does not wake at
  all. Wi-Fi is then fully off and only the IR remote switches the
  projector on. The trigger is unknown; it seemed to depend on time, not on
  how the projector was switched off. Whether the Wi-Fi band (6 GHz versus
  2.4 GHz) matters is being tested.
- **Second connection:** accepted, but greeted only after the first one
  closes. While another app is connected, the projector therefore looks
  exactly like a projector in deep standby.
- **`%3ASPR <n>` sets the aspect ratio** for every value from `0` to `9`,
  and `%3ASPR ?` reads the new value back, but only while an HDMI signal is
  playing. On the home screen without a signal it is locked: a new value
  returns `ERR2`, re-sending the current value returns `ERR3`.

| `%3ASPR` | Aspect ratio |
| --- | --- |
| `0` | Auto |
| `1` | 4:3 |
| `2` | Zoom |
| `3` | 16:9 |
| `4` | 21:9 |
| `5` | 32:9 |
| `6` | Anamorphic 16:9 |
| `7` | Anamorphic 2.39:1 |
| `8` | Anamorphic 1.85:1 |
| `9` | Anamorphic 2.0:1 |

## Undocumented commands: probe on the VisionMaster Pro2 (2026-10-31)

Firmware V02.01.00E.Q0718, projector on, SDR 1080p 60 Hz playing, sound
through an AV receiver. Only read-only `?` queries were sent, 25 per session.
1,561 guessed codes were tried:

- 324 names in each of classes 1, 2 and 3: common projector, TV and PJLink
  setting abbreviations (picture adjustments, noise reduction, 3D, keystone,
  zoom and focus, projection, light, fan and power, identity, audio, input
  and CEC, playback, motion, HDR).
- Every ordered 4-letter abbreviation that keeps the first letter of 33
  setting words (for example BRIGHTNESS, CONTRAST, SATURATION, SHARPNESS,
  SOUND, PICTURE), class 3.

Every code not listed below answered `ERR1`.

| Query | Reply | Meaning |
| --- | --- | --- |
| `%1INF1 ?`, `%2INF1 ?` | `AWOL VISION` | Manufacturer (standard PJLink) |
| `%1INF2 ?`, `%2INF2 ?` | `VisionMaster Pro2` | Product name (standard PJLink) |
| `%3SNDM ?` | `ERR3` | Exists, not available now. Probably sound mode |
| `%3AUDI ?` | `ERR3` | Exists, not available now. Audio, meaning unknown |
| `%3BASS ?` | `ERR3` | Exists, not available now. Probably bass |
| `%3TREB ?` | `ERR3` | Exists, not available now. Probably treble |

The four audio codes may answer when the projector's own speakers play.
No code was found for brightness, contrast, saturation, sharpness, tint,
noise reduction, keystone, 3D or playback state. None of these codes is
used by the integration.

## Open questions (to be measured on real hardware)

- What `%3SNDM`, `%3AUDI`, `%3BASS` and `%3TREB` answer when the
  projector's own speakers are used.
- The `%3SINF` reply for audio other than PCM.
- Why the Pro2 reports BT.709 primaries for a BT.2020 HLG file.
- The motion enhancement names the Pro2 shows in its own menu (it refuses
  `%3MOTN 2`, Film in both sheet tabs).
- Which fan and temperature slots are filled on other models.
- What the extra `%2SVER` fields (`83`, `OEM01.0.0.0`) mean.
- Whether `%2ERST` is supported on other models or firmware.
- Whether `%2SRCH` is answered while the projector is in standby (that would
  allow telling standby apart from "another controller is connected").
- Whether the Pro2 ever leaves light standby for a silent or unreachable
  state, and after how long.
