# Project status — 2026-12-31

This is a code-and-documentation review of the local tree, not a hardware validation or a live CI report. Runtime/installer changes in Git were last made on 2026-08-17; later dashboard regeneration does not itself mean that runtime code or upstream snapshots were updated. The roadmap states design intent; this document distinguishes that intent from the currently wired behavior.

## Architecture and dependencies

Audio runs from a producer through ALSA `pcm.camilladsp` and the kernel `snd-aloop` device into the separate CamillaDSP process and then the DAC. The Rust controller reads the loopback state and controls CamillaDSP over WebSocket; it is not in the audio data path. The installer configures the ALSA device, initial CamillaDSP configurations, the GUI, autostart and pCP integration.

The installed CamillaGUI 4.1 is a browser frontend plus a Python backend. Its bundle contains a Python environment, pyCamillaDSP (the WebSocket client) and camilladsp-plot (including config validation). The separate GUI 5 beta replaces that backend with Rust; camilladsp-plot is deprecated for v5. The Rust daemon itself uses neither Python nor pyCamillaDSP. The official `camilladsp-controller` is tracked as a reference, not installed by this project.

## Implemented and wired

- `src/main.rs` constructs the Linux `/proc/asound` loopback observer, v4 WebSocket adapter, config-patch synchronizer and reconciliation loop.
- `src/reconcile.rs` reads fresh source/DSP snapshots, checks transport state and coordinates rate synchronization and error handling. `src/rate_sync/config_patch.rs` changes the runtime rate field; when inactive it reads and patches the previous config before sending it back. The intent is to preserve GUI changes and avoid writing user YAML.
- `src/source/alsa_loopback.rs` contains `/proc`-based source observation and a source-change polling trigger. The current binary **does not wire that trigger**: it constructs `PollingTrigger` at the default safety interval of 30 seconds. The loop waits for its first trigger before its first read; changes may therefore wait up to the polling interval, plus processing or retries. Event subscriber implementations are also not wired in `main.rs`.
- The v5 adapter is a development/canary implementation based on an older snapshot; its wire format does not match the released 5.0.0-beta.3 protocol. Do not use it as a working v5 adapter.
- `install_picorecdsp.sh` downloads and verifies CamillaDSP 4.1.3 and CamillaGUI 4.1.0 and a controller artifact from the rolling `installer-latest` release (or `PICORECDSP_RELEASE_TAG`). It stages a `.tcz`, routing, boot scripts, statefile and default configs; the WebSocket smoke test is optional and disabled by default. These version defaults are not a validated production pin; a rolling controller tag is not an immutable release.

## Confirmed runtime blocker — 2026-12-31

A live check against the official CamillaDSP 4.1.3 binary returned `{"GetVersion":{"result":"Ok","value":"4.1.3"}}`. The v4 adapter's `command` method instead expects a top-level `Ok` field, so it rejects this successful reply as a protocol error. The `SetConfigValue` request also uses an object where the v4 server expects a tuple. The production runtime therefore cannot be considered operational against its configured 4.1.3 baseline. Fix and verify the real v4 protocol with integration tests before any hardware or release claims. See `src/camilla/protocol_v4.rs`.

## What remains open

1. **Hardware validation:** no completed Gate 12 report is recorded. Exercise real piCorePlayer versions, Raspberry Pi models, USB/I2S DACs, both rate families, sources and handovers, repeated rate changes, long playback, GUI activity and recovery from failures.
2. **Response time and startup:** evaluate and test source-trigger wiring against real loopback behavior. Do not assume the present 30-second polling is acceptable for track changes.
3. **GUI concurrency:** unit tests exercise intended Apply/Save and rate-change scenarios. Fresh reads narrow, but cannot eliminate, a race with a concurrent GUI update without an upstream atomic revision mechanism. Verify on the actual GUI and engine.
4. **Install/recovery:** validate a fresh install and reboot on target hardware, including routing, rollback, persistence, release artifact availability and checksums. The installer is not an upgrade/migration solution.
5. **Compatibility and release:** test one explicitly pinned engine/GUI/controller/OS combination; verify the v5 adapter and protocol separately before switching. Update the roadmap and checklist using actual evidence.
6. **Upstream monitoring:** verify the workflow and probes actually update the desired sources and results. The dashboard generation timestamp is not a snapshot timestamp; its checked-in source snapshots currently report 2026-08-17 and capability results are pending. `upstream/manifest.yml` does not currently list pyCamillaDSP or camilladsp-plot as source entries despite their GUI role.

## Monitoring audit update — 2026-12-31

The GitHub run on 2026-12-28 confirmed the capability canary failed all three checkouts but reported success; it uploaded empty artifacts. The sync job also returned no kernel files after truncated GitHub tree responses. Local fixes and remaining limitations are described in [upstream/WORKFLOWS.md](../upstream/WORKFLOWS.md). Those changes have not yet been deployed or verified in GitHub Actions. Automatic removal recommendations are disabled until tests actually cover their stated criteria.

## Upstream context checked 2026-12-31

- GUI 5 beta replaces the Python backend with Rust, and [camilladsp-plot is deprecated for v5](https://github.com/HEnquist/pycamilladsp-plot/tree/next5). The v5 WebSocket protocol has a [breaking message format change](https://github.com/HEnquist/camilladsp/pull/493). The project is waiting for final v5 before considering migration.
- The upstream [CamillaDSP release page](https://github.com/HEnquist/camilladsp/releases) lists 4.1.3 as the latest stable and 5.0.0-beta.3 as a prerelease. This is a release-page observation, not a test of this repository against the beta.
- Upstream [CamillaDSP controller](https://github.com/HEnquist/camilladsp-controller) supports an ALSA listener and rate-specific or adapted configs. Compare it with the local controller, especially GUI runtime-config continuity, before assuming either has equivalent behavior.
- Upstream [ALSA documentation](https://github.com/HEnquist/camilladsp/blob/master/backend_alsa.md) describes `stop_on_inactive` for releasing a loopback capture when its producer stops. That does not by itself establish the complete local rate-switching behavior.
- [pyCamillaDSP](https://github.com/HEnquist/pycamilladsp), [camilladsp-plot](https://github.com/HEnquist/pycamilladsp-plot), the GUI, ALSA, Linux `snd-aloop`, and the actual pCP kernel are all relevant dependencies. Their changes have not been comprehensively audited here.

## Evidence and reading guide

[README](../README.md) is the entry point; [roadmap](../piCoreCDSP_v2_Roadmap.md) records intended architecture; [checklist](../ROADMAP_CHECKLIST_v2.md) records detailed historical implementation and test claims. A mock test named after a producer, GUI operation, crash or DAC does not run that real component. Likewise, a checked gate is not proof of real-hardware acceptance. The actual CI workflow is in [ci.yml](../.github/workflows/ci.yml); no live CI run was verified as part of this review.
