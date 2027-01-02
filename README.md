# piCoreCDSP v2

An experimental piCorePlayer integration for CamillaDSP: an installer, an ALSA loopback audio path, CamillaGUI and a small Rust controller that coordinates source sample rates with CamillaDSP.

**Status (2026-12-31): implementation in progress; not hardware validated or ready for a production release.** The controller and installer exist, but a live check found that the v4 WebSocket adapter rejects successful CamillaDSP 4.1.3 replies; the hardware gate is also open. The checked boxes in the development checklist include unit-test and implementation milestones; they are not proof of end-to-end operation on a Raspberry Pi. See [project status](docs/STATUS.md) for what is implemented, what remains unverified, and the next steps.

## How the pieces fit together

```text
Squeezelite / AirPlay / Bluetooth
              │
              ▼
      ALSA pcm.camilladsp → snd-aloop → CamillaDSP → DAC
                              │              ▲
                              ▼              │ WebSocket
                       Rust controller ──────┘
                                             ▲
Browser → CamillaGUI frontend → Python GUI backend
                                (pyCamillaDSP, camilladsp-plot)
```

The Rust daemon observes the loopback source and uses the public CamillaDSP WebSocket API. It does not process audio samples or use Python. The **current installation does include Python**: the official CamillaGUI 4.1 bundle contains its backend and Python environment, including pyCamillaDSP and camilladsp-plot. GUI 5 beta replaces the Python backend with Rust; this project is waiting for the final 5 release before considering a migration. The upstream Python `camilladsp-controller` is a reference implementation, not a component installed by this project.

Unlike the [JWahle/piCoreCDSP](https://github.com/JWahle/piCoreCDSP) package, which uses an ALSA plugin to start CamillaDSP and feed it audio over stdin, v2 uses `snd-aloop` and a separate controller. Both approaches use CamillaDSP; performance and reliability on a given device must be measured.

## What exists today

- A Rust controller with a loopback observer, WebSocket adapter, reconciliation loop, rate synchronization and recovery logic. The entry point currently uses the v4 adapter and a **30-second polling trigger**; the faster source-change trigger exists but is not wired into the daemon. The first reconciliation also waits for the trigger.
- An installer that assembles a Tiny Core extension, configures ALSA and piCorePlayer routing, creates initial configurations and arranges startup. It is intended for a fresh installation and changes system configuration.
- Automated Rust tests, installer-template tests, CI and upstream capability probes. Tests using mocks do not establish hardware or GUI interoperability.
- A v5 protocol adapter used as a development/canary path, not the runtime adapter selected by `main.rs` and not validated here against current v5 releases.

The installer currently selects **CamillaDSP v4.1.3** and **CamillaGUI v4.1.0**, and downloads a rolling controller build from the `installer-latest` release. These are implementation defaults, not a hardware-validated release stack. Version selection and hashes are defined in [install_picorecdsp.sh](install_picorecdsp.sh).

## Installation and development

The installer targets piCorePlayer on ARM (`aarch64` and `armv7`), requires user `tc`, and uses `sudo` internally. It requires `snd-aloop` and downloads release artifacts. Its `--dry-run`, `--playback-device` and `--keep-downloads` options are documented by `--help`; dry-run still performs preparatory checks and downloads, so do not assume it makes no changes. **Use a disposable/test installation until hardware validation is complete.**

The controller binary is Linux-only; a normal macOS binary build intentionally fails because it reads `/proc/asound`. CI runs formatting, Clippy, tests and Linux ARM builds; see [.github/workflows/ci.yml](.github/workflows/ci.yml). Tests and CI results must be checked for the actual revision rather than inferred from the checklist.

## Documentation

- [Current project status](docs/STATUS.md) — architecture, known limits, evidence and next steps.
- [v2 roadmap](piCoreCDSP_v2_Roadmap.md) — architectural goals and design decisions; some future-version assumptions are historical.
- [Development checklist](ROADMAP_CHECKLIST_v2.md) — detailed work items; see its evidence note before interpreting checked boxes.
- [Upstream dashboard](upstream/status.md) and [monitoring workflow](upstream/WORKFLOWS.md) — audit, monitoring limitations and how to interpret results; check snapshot dates independently of dashboard generation time.
- [Contribution instructions](.github/copilot-instructions.md) — rules for future implementation work.

The previous dual-backend v1 is archived in Git at tag `v1-final` and branch `v1-archive`; it is not the architecture of the current tree. Licensed under [MIT](LICENSE).
