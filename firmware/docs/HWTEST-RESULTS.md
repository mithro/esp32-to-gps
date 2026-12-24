# Bench results

Results of [the bench runbook](bench-runbook.md), newest first.

## Current bench (as of 2026-12-24)

All three test nodes (`esp32-gps-lc29h`, `esp32-gps-max-m10s` and
`esp32-gps-gt-u7`) are on rpiz-gps and share **one active helical antenna (L1,
L2 and L5) through a 4-way splitter** (WGF-4-1100/1700-SMA, 1100 to 1700 MHz):

![The ESP32 GPS bench](../../docs/images/bench-esp32.svg)

* **RF1+DC: the LC29H**, which **supplies the DC bias** that powers the
  antenna. The antenna, and with it every receiver's signal, depends on the
  LC29H node being powered.
* **RF2: the MAX-M10S.**
* **RF3: the GT-U7.**

The LC29H(AA) can use L1 and L5 from this antenna. The u-blox 7 (GT-U7) and
the u-blox M10 (MAX-M10S) are single-band L1 receivers (u-blox's u-blox 7 and
MAX-M10S data sheets). No results are recorded here with this antenna yet:
the rows below are from the bench before it.

**The LC29H's divider on R1 is not fitted** (found 2026-12-24), so GPIO4 has
driven that pin at 3.3 V, above its 3.08 V maximum. That pin carries the
commands, so the LC29H's open fault of 2026-10-08 below, no answer to
`$PQTMVERNO`, may be related; nothing has shown that it is.

### Until 2026-12-24

The shared antenna was an active GPS puck (HQXHQ), and the GT-U7 powered it
from RF1+DC, with the LC29H on RF3. This page used to call that antenna
L5-only. Its listing says L1 only (1575.42 MHz), which is also what the two
single-band receivers' fixes below suggest.

| Date | Receiver | Firmware (fork SHA) | Steps passed | Notes |
|---|---|---|---|---|
| 2026-11-22 | u-blox M10 (MAX-M10S), `esp32-gps-max-m10s`, 10.1.90.75 | `e43b15c`, no IPv6 | none recorded; step 5 partial (3D fix only, `HAcc` not usable) | shared puck antenna via the splitter (see above). 3D fix, 16 satellites used, about 17.5 h after power-up; `HAcc` / `VAcc` read 0.000 and speed 2.5 m/s while static, so its accuracy fields are not trusted yet |
| 2026-11-22 | u-blox 7 (GT-U7), `esp32-gps-gt-u7`, 10.1.90.76 | `e43b15c`, no IPv6 | none recorded; step 5 partial (3D fix only) | shared puck antenna, powering it. 3D fix, 8 satellites, `HAcc` 6.0 m |
| 2026-11-22 | Quectel LC29H(AA), `esp32-gps-lc29h`, 10.1.90.77 | `e43b15c`, no IPv6 | none recorded; step 5 partial (3D fix only) | shared puck antenna. 3D fix, 22 satellites, `HAcc` 9.7 m |

"3D fix only": step 5 also asks for a position right for the bench, and these
rows record no check against the bench's known location.

## USB console faults (2026-11-22 to 2026-12-02)

Two more firmware faults, after the three found at bring-up (see below):

* **The nodes vanished from USB after any real power-up** (found 2026-11-22,
  [#10](https://github.com/mithro/esp32-to-gps/issues/10)): Tasmota waits only
  250 ms at boot for a USB host, then tears the USB-Serial-JTAG console down
  and leaves D+/D- driven low, so the node never enumerates until its next
  reset. rpiz-gps's USB comes up about 6 s after a shared power-up and a hot
  plug takes longer than 250 ms, so it always lost; it only worked on
  2026-10-08 because esptool's reset keeps the USB link alive. Fork `b7681ad`
  (mithro/Tasmota#3) keeps the USB console whatever happens at boot. Measured
  on 2026-11-22 after an OTA `Upgrade` of all three: each enumerated on
  rpiz-gps (`/dev/gps-gt-u7`, `/dev/gps-max-m10s`, `/dev/gps-lc29h`). The GT-U7
  was then restarted with its hub port disabled, left 2 min 53 s with no host,
  and enumerated within a second of the port coming back. `Status 1` over each
  USB console answers; HTTP commands still take 0.13-0.32 s with nothing
  reading the port; the LC29H kept its 3D fix, corrections and PPS.
* **Console replies were cut short even with a host reading them** (found
  2026-12-01 by a code review of that fix): fork `4e5c0ac`'s TX timeout of 0
  made arduino-esp32 3.3.12's `HWCDC::write()` drop whatever did not fit its
  256-byte ring, and `HWCDC::flush()`, called after every console command,
  empty the ring. `Status 0` typed at the MAX-M10S's console came back whole 0
  times in 12, and at the GT-U7's 0 in 20. mithro/Tasmota#4 sets the timeout
  to 1 ms and skips that `flush()`. Measured on the MAX-M10S on 2026-12-02,
  running #3 and #4 merged locally (the same code as the pinned `ca62476`; only
  a comment differs): 20 of 20 whole; HTTP `Status 1` median 0.127 s, max
  0.422 s with nothing reading the port, against 0.105 s / 0.199 s on the GT-U7
  at timeout 0.

## Earlier (2026-10, before the shared antenna)

| Date | Receiver | Firmware (fork SHA) | Steps passed | Notes |
|---|---|---|---|---|
| 2026-10-08 (evening) | u-blox M10 (MAX-M10S), `esp32-gps-max-m10s`, 10.1.90.75 | `e43b15c`, no IPv6 | 0, 1, 2, 3, 8 | on ansells-iot, MQTT to ha.welland, 81 HA entities; corrections Connected on ADDE_RTCM3, 369125 bytes, 1054 frames, 0 bad CRC. No fix yet (0 satellites in view: antenna placement to check) |
| 2026-10-08 (evening) | u-blox 7 (GT-U7), `esp32-gps-gt-u7`, 10.1.90.76 | `e43b15c`, no IPv6 | 0, 1, 2, 3, 8 | as above; ADDE_RTCM23 streaming (21925 bytes; RTCM 2.3 is not framed, so 0 frames is expected). 32 satellites in view, no fix yet |
| 2026-10-08 (evening) | Quectel LC29H(AA), `esp32-gps-lc29h`, 10.1.90.77 | `e43b15c`, no IPv6 | 0, 2, 3, 8; **1 now fails** | as above; ADDE_RTCM3 streaming, 911 frames, message types 1077 1087 1097 1117 1127 1033 4094 1006 1230 1013 1042 1045 1046 1019 1020 1044. **Open:** after the first boot the LC29H no longer answers `$PQTMVERNO` (model and firmware null, `GpsReinit` gives "receiver not identified", with corrections on or off); running on `GpsModule lc29h` |
| 2026-10-08 | u-blox M10 (MAX-M10S breakout), ESP32 44:1B:F6:2E:A9:A4 | `8c8defb` | 0, 1, 3 | first flash; `GPS: identified u-blox M10 (m10) at 38400 baud`. SPG 5.10, hardware 000A0000, protocol 34.10. NMEA 720 -> 2064, UBX 3, 0 bad, between reads at uptime 00:01:03 and 00:02:55. No fix yet; no WiFi set, so corrections not tried |
| 2026-10-08 | u-blox 7 (GT-U7), ESP32 44:1B:F6:2F:18:78 | `8c8defb` | 0, 1, 3 | first flash; `GPS: identified u-blox 7 (ublox7) at 9600 baud`, then moved to 38400. Firmware 1.00 (59842), hardware 00070000, protocol 14.00. NMEA 185 -> 399, UBX 604 -> 1267, 0 bad. 16 GPS satellites in view, no fix yet; antenna OK. No WiFi set |
| 2026-10-08 | Quectel LC29H(AA), ESP32 E8:3D:C1:8C:5C:BC | `8c8defb` | 0, 1, 3 | first flash; `GPS: identified LC29H(AA) (lc29h) at 115200 baud`. Firmware LC29HAANR11A05S, hardware AG3335M. NMEA 1427 -> 3075, 0 bad. No fix yet; its clock read 2080-01-06 before a fix. No WiFi set |

Bring-up on the network, 2026-10-08 evening (WiFi set over the USB console,
then `gdoc2netcfg tasmota configure`), found three firmware faults, each fixed
and measured on these nodes:

* **Every HTTP command took 2.0-2.3 s** (so gdoc2netcfg's 2 s scan never saw
  the nodes) and the main loop stalled for a minute at a time: with no host
  reading the USB console, arduino-esp32 3.3.12's `HWCDC::write()` waits up to
  2 s per write. Fork `4e5c0ac` sets its TX timeout to 0: 0.06-0.35 s after.
  (Since replaced by 1 ms: see USB console faults above.)
* **The LC29H set the clock to 2080-01-06**: its void RMCs carry a placeholder
  date that the NMEA parser took as valid. Fork `e43b15c` takes RMC's date only
  from a valid fix (host test added).
* **About half of all boots had no DNS server, so no MQTT**: the iot VLAN's
  router advertisements (RDNSS) replaced the DHCPv4 DNS server in lwIP's one DNS
  table, and Tasmota restored it only if it had seen it first (shown by
  instrumenting `WiFiHelper::scrubDNS`: `from(2404:e80:a137:190::1) to
  (0.0.0.0) save4 0.0.0.0` on a failing boot). The nodes get no global IPv6
  there, so the build drops IPv6 (`-UUSE_IPV6`): 12 of 12 restarts kept DNS,
  against 1 of 6, 3 of 10 and 2 of 4 before.

The nodes were then upgraded over the air (Tasmota `Upgrade`, served from
another host on the iot VLAN), which keeps their settings. Still to do then:
satellites, a fix, time and PPS (steps 4-7), and whether the receivers use the
corrections (step 9).
With the shared antenna, by 2026-11-22, all three had a 3D fix (part of step
5); the rest of step 5 and steps 4, 6, 7 and 9 are still to do.

On 2026-10-17, after 8 days 20 hours up, all three were still on WiFi and MQTT
with corrections streaming (ADDE_RTCM3 1.87 GB and 5.6 million frames to each of
the M10 and LC29H, 0 and 1 bad CRC; ADDE_RTCM23 78 MB to the GT-U7), but none
had a fix: the M10 had 57 satellites and the GT-U7 46 in view, the LC29H none,
and no satellite on any of them had a signal strength (`CNo` null), so none was
being tracked. The in-view counts come from almanac predictions, so the antennas
most likely do not see the sky. The next step then was to move the antennas to a
window or outside; by 2026-11-22 the nodes were on the shared antenna described
above.

The first flash, 2026-10-08: all three on rpiz-gps, flashed over USB with the
factory image built by `firmware/build.py` at the pinned commit (build-info `built`
2026-10-08T14:30:35+10:30, `pinned` true, `fork_dirty` false), GPIO1 / 3 / 4
set to GPS PPS / GPS RX / GPS TX from the console. Each node found and
identified its receiver on its own at first boot (`GpsModule auto`), and
`GpsConfig` remembers it. The udev names they have on rpiz-gps are in
[hardware/udev/](../../hardware/udev/).
