# ABadMemUnit v1.3 (Universal)

**BadUpdate v1.3** ported to the Memory Unit-based ABadAvatar entry point for
dashboard **17559**. This is the final universal-profile release: one
ready-made profile works with the Memory Unit in either slot (Mu0 or Mu1), and
Stage1 searches `\Device\Mu0\BadUpdatePayload` then
`\Device\Mu1\BadUpdatePayload`. Flight-tested on the console, offline, in both
Mu0 and Mu1 slots.

## Assets

| Asset | Description | Size | SHA-256 |
| --- | --- | --- | --- |
| `ABadMemUnit-v1.3-Universal.zip` | Final universal Memory Unit release (Mu0 and Mu1) | 124,939,151 bytes (119.2 MiB) | `c28b310a22fc80ab5b3835cf0f18b7b5ba181061d09c21cd35401bb15c75ca1a` |

The archive has a single root directory `ABadMemUnit-v1.3-Universal/`
containing `BadUpdatePayload/` (9 files), `Content/` (with the ready-made
profile), `name.txt`, `ExtendedSystem.Partition`, `launch.ini`,
`README - IMPORTANT.txt` and the bundled applications/homebrew. The ready-made
release directory is
`/mnt/storage/Xbox 360/Modding/AbadAvatar's/ABadMemUnit-v1.3-Universal`.

## What's changed

- **One universal profile for Mu0 and Mu1.** A single ready-made profile works
  with the Memory Unit in either slot; a separate Mu1 profile is not needed.
  Stage1 (`Stage1/Avatar/BadUpdateExploit.asm`, 6212 bytes) creates the
  `PAYLOAD:` symlinks (`\??\PAYLOAD:` / `\System??\PAYLOAD:`) and tries
  `\Device\Mu0\BadUpdatePayload` → `\Device\Mu1\BadUpdatePayload`; the payload
  must be on the Memory Unit, and Mu0 has priority if both slots are populated.
- **Stage1 loader.** Stage1 reads `BadUpdateExploit-Avatar-Data.bin` (884 B)
  into `RuntimeDataSegmentAddress` (`0x43570000`) and
  `BadUpdateExploit-Avatar-2ndStage.bin` (362576 B) into
  `second_stage_chain_addressA` (`0x43270000`), then performs a stack pivot.
  `Stage1/Avatar/Avatar.asm` only holds `XPhysicalAlloc`/
  `XSetThreadProcessor` and the addresses (`RawFileAddress=0x43AB9AC8`).
- **Profile and payload.** The ready-made profile
  `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` is 335872 bytes
  and is used as-is. Do not modify the profile file. The payload directory is
  `BadUpdatePayload` (9 files) and the AVATAR binaries use the
  `BadUpdateExploit-Avatar-*` names.
- **Code synchronization.** Sources are synchronized with
  `bibarub/Xbox360BadUpdate` branch `avatar-v1.3-mine`.
- **Separate data segment.** `Common/BadUpdateExploit-Data.asm` wraps
  `BadUpdateExploit_Data_h.asm` + `BadUpdateExploit_Data.asm` and produces
  `BadUpdateExploit-Avatar-Data.bin`.
- **Stage2 v1.3.** Adds the cipher-text lookup table, collision search and
  boot-animation recovery. Boot-animation recovery must not be disabled
  (`bootanim.xex`).
- **Stage3 in C++/ObjLink.** Built from `Stage3/BadUpdateExploit/` and linked
  with `Stage3/ObjLink`; the prebuilt `BadUpdateExploit-Avatar-3rdStage.bin` is
  6768 B and loaded at `0x90110000`. The legacy `0x10000`-byte `4E 80 00 20`
  padding is not required for this v1.3 binary.
- **Build script.** `build_exploit.bat AVATAR|RBB [RETAIL_BUILD|DEBUG_BUILD]`
  builds `AVATAR` with `GAME_INC_DIR=Stage1\Avatar`, `STAGE3_BASE_ADDR=90110000`
  and `GAME_SAVE_EXPLOIT=1`; there is no Mu1 switch. Stage3 is built/linked only
  when `XEDK` is defined and `Tools\ObjLink\ObjLink.exe` plus
  `Stage3\BadUpdateExploit.obj` exist; otherwise the prebuilt Stage3 is used.
  For `AVATAR` the outputs are `BadUpdateExploit-Avatar-Data.bin`,
  `BadUpdateExploit-Avatar-2ndStage.bin` and
  `BadUpdateExploit-Avatar-3rdStage.bin`.

## Memory Unit slots (Mu0 and Mu1)

Stage1 tries `\Device\Mu0\BadUpdatePayload` first and then
`\Device\Mu1\BadUpdatePayload`, so one profile covers both slots. The
`BadUpdatePayload` folder (9 files) must be on the Memory Unit inserted in the
Mu0 or Mu1 slot; if both Memory Units are present, Mu0 has priority.

## Requirements and installation

1. Dashboard **17559** with the Avatar update data is required.
2. Disconnect Ethernet and Wi-Fi, and turn **auto login off** (the profile
   selection screen must appear).
3. Insert the Memory Unit into either slot (Mu0 or Mu1; if both are present,
   Mu0 has priority).
4. Extract `ABadMemUnit-v1.3-Universal.zip` and copy the contents of the root
   folder `ABadMemUnit-v1.3-Universal/` (`BadUpdatePayload/`, `Content/`,
   `launch.ini`, etc.) to the root of the Memory Unit. Make sure
   `BadUpdatePayload/` is on the Memory Unit.
5. The avatar item/Stage1 is already in the included ready-made profile. Do
   not modify the profile file; use the ready-made profile from the release
   as-is. `BadUpdatePayload/default.xex` is XeUnshackle-Max v1.0.0 and may be
   replaced with your own retail `default.xex`.
6. Do not log in to the exploit profile. Do not move or delete the profile or
   `BadUpdatePayload` after launch. The exploit is non-persistent and lives only
   until the console is powered off or rebooted.

## Contents

`BadUpdatePayload/` contains 9 files:

- `BadUpdateExploit-Avatar-Data.bin` — 884 B, SHA-256
  `7b9834fa31fb880b88bff0479852a7beb6cb998326cb6c49c46f594340ae2bcd`
- `BadUpdateExploit-Avatar-2ndStage.bin` — 362576 B, SHA-256
  `56e3b4d74eddbb848c5cb308b34ae08511f799c62bbec3decfa399c4c2a0798a`
- `BadUpdateExploit-Avatar-3rdStage.bin` — 6768 B, SHA-256
  `b75bed8e51448c651a18f2ea9935e91374fba8a51debcc17afb439d49f2ef6fd`
- `BadUpdateExploit-4thStage.bin` — 65920 B, SHA-256
  `25a75b533b110973ea1b94967bf0dff1bbb82e621fa145f12b7862f1e13d3cc9`
- `GamerProfile.xex` — 110592 B, SHA-256
  `a99fb2ae20c4b3ffab9fa5f6a73e5766b49fbed5716e8b4d3752d1b97b83aad4`
- `update_data.bin` — 45360 B, SHA-256
  `141604af68d4ccd24663ce7cad56ad1e2a9ed9467dbb629159ad4d2d6c837cb7`
- `xke_update.bin` — 20480 B, SHA-256
  `88f456c0b0091d691b3723dea190b428b3002443c13b7171b0ae9dafc92b5402`
- `default.xex` — 3917824 B, XeUnshackle-Max v1.0.0, SHA-256
  `73a564354dfeced5b59aae61c0ed97ecc774d62f30af916f1f711d94e2dc9650`
- `BadStorage.xex.dll` — 28672 B, SHA-256
  `a94eb5a71af2c4fb8960b6d7dcb6aa34845d41b9b928ec7431969d75e2dbfde2`

`Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` — the ready-made
profile, 335872 B. Do not modify the profile file; use it as-is.

## Verification

- `python3 validate_final.py`: `65 PASS, 3 WARN, 0 ERROR`.
- `unzip -t ABadMemUnit-v1.3-Universal.zip` passes; the archive has a single
  root directory `ABadMemUnit-v1.3-Universal/`; `BadUpdatePayload/` contains 9
  files with the SHA-256 values listed above; no old payload directory or old
  file names remain.
- Hardware flight test of this universal-profile release succeeded on the
  console, offline, with the Memory Unit in **both Mu0 and Mu1** slots.
- Stage3 uses the prebuilt binary from upstream v1.3; rebuilding Stage3 from
  C++ requires the Xbox 360 XDK, ObjLink and `Stage3/BadUpdateExploit.obj`.

## Safety

- **Dashboard 17559 only.** Do not use with other kernel versions.
- **Non-persistent exploit.** It lives only until the console is powered off or
  rebooted.
- **Offline only.** Disconnect Ethernet and Wi-Fi before use, do not log in to
  the exploit profile, and never use this on Xbox LIVE.
- **Memory Unit only.** The profile works in either Memory Unit slot (Mu0 or
  Mu1); `BadUpdatePayload` must be on the Memory Unit. Do not move or delete
  the profile or `BadUpdatePayload` after launch.
