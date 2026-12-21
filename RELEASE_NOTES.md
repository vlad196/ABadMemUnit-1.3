# ABadMemUnit v1.3

**BadUpdate v1.3** ported to the Memory Unit-based ABadAvatar entry point for
dashboard **17559**. This is a fixed re-release of v1.3 (same tag): the first
v1.3 package did not launch because its profile was invalid. The released
build is for the left Memory Unit port (Mu0); Mu1 is not included (see
"Why Mu1 is not included" below).

## Why the first v1.3 release did not work

- The profile `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` is a
  signed CON/STFS package with SHA-1 block hash tables and an RSA-1024
  signature.
- The first v1.3 package took an old profile and hex-edited Stage1 into the
  avatar item without recalculating the STFS block hashes (block `0x2c000` and
  the tables around `0xa300`/`0x28048`) and without re-signing with the console
  key (`XeKeysConsolePrivateKeySign`).
- As a result the block hash did not match the table (`sha1(block 0x2c000)` was
  `fc82da60…` instead of the expected `f228a166…`), the package was invalid,
  the console did not expose the avatar item, and the exploit never launched.

## Fix

- The release now uses the signed beta profile from `ABadAvatar_v1.3-beta.zip`
  (SHA-256 `4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`,
  335872 bytes), copied as-is; its block hashes and signature are valid.
- Code is synchronized with `bibarub/Xbox360BadUpdate` branch
  `avatar-v1.3-mine` (the working `ABadAvatar v1.3-beta`).
- Stage1 is a multi-device loader: it creates the `PAYLOAD:` symlinks
  (`\??\PAYLOAD:` / `\System??\PAYLOAD:`) and tries
  `\Device\Mass0\BadUpdatePayload` → `\Device\Mu0\BadUpdatePayload` →
  `\Device\Harddisk0\Partition1\BadUpdatePayload`; it reads
  `BadUpdateExploit-Avatar-Data.bin` (884 B) into `RuntimeDataSegmentAddress`
  (`0x43570000`) and `BadUpdateExploit-Avatar-2ndStage.bin` (362576 B) into
  `second_stage_chain_addressA` (`0x43270000`), then performs a stack pivot.
- The payload directory is `BadUpdatePayload` (9 files) and the AVATAR binaries
  use the `BadUpdateExploit-Avatar-*` names.
- Only Mu0 (left/first slot) is shipped; Mu1 is not included and its asset
  and directory were removed from the release.
- Packaged beta was flight-tested successfully on hardware on Mu0: ~95%
  success in ~2 seconds.

## Assets

| Asset | Description | Size | SHA-256 |
| --- | --- | --- | --- |
| `ABadMemUnit-v1.3-Mu0.zip` | Fixed Mu0 Memory Unit release (`\Device\Mu0\BadUpdatePayload\...`, signed beta profile, left/first slot only) | 124,938,151 bytes (119.2 MiB) | `1b5a72094a28579f566d2c09e5057162e8138f349a42133776ee705479141b31` |

The archive has a single root directory `ABadMemUnit-v1.3-Mu0/` containing
`BadUpdatePayload/` (9 files), `Content/` (with the signed beta profile),
`name.txt`, `ExtendedSystem.Partition`, `launch.ini`, `README - IMPORTANT.txt`
and the bundled applications/homebrew.

## Why Mu1 is not included

Mu0 and Mu1 are the same project/container and differ only in the device path
in the Stage1 avatar item (`\Device\Mu0\BadUpdatePayload` vs
`\Device\Mu1\BadUpdatePayload`). They are alternative packages: they are not
used together and do not fall back to each other. No Mu1 asset is shipped
because:

- The original `GamzMaka12/ABadMemUnit` repository does not publish a signed
  Mu1 profile for v1.3 (no profiles or signing scripts; the old `aBadMu1.zip`
  release contains an ABadAvatar 1.0 profile, incompatible with v1.3-beta).
- The signed `bibarub/ABadAvatar_v1.3-beta` profile has only the `Mu0` path in
  Stage1 (Stage1 searches Mass0 → Mu0 → Harddisk0).
- The profile is a CON/STFS package with SHA-1 block hash tables and an
  RSA-1024 signature, so a one-byte hex edit without recomputing hashes and
  re-signing invalidates it.

To make a Mu1 profile yourself (full steps in `README.md`):

1. Start from the shipped signed v1.3 profile
   (`sha256 4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`).
2. Change `0x30` → `0x31` at offset `0x2e2fe` (`\Device\Mu0\BadUpdatePayload`
   → `\Device\Mu1\BadUpdatePayload`; block `0x2e000`).
3. Recalculate the STFS SHA-1 of block `0x2e000`, its hash-table entry, the
   affected tables/top hash and the header hash (`0x344..0xA000`).
4. Re-sign the CON header (`0x22C..0x344`, PKCS#1 v1.5 SHA-1) with the key
   of your own console (`XeKeysConsolePrivateKeySign` or your own keyvault)
   or a publicly known community key — the Horizon public key (`con_*`,
   consoleID `0912ba26e3`, certificate `X803395-001`) is explicitly allowed
   and is published in open source. Never use personal keys/keyvaults of
   other people without their explicit permission. Verify hashes/signature.
5. Put the profile on the Mu1 memory unit with the same 9 `BadUpdatePayload`
   files.

## Highlights

- **Compact multi-device Stage1 loader.** `Stage1/Avatar/BadUpdateExploit.asm`
  creates the `PAYLOAD:` symlinks and tries Mass0, Mu0 and Harddisk0 payload
  locations in that order, reading the Avatar data/2nd-stage files with
  `XeKeysReadFile` before the stack pivot. `Stage1/Avatar/Avatar.asm` only holds
  `XPhysicalAlloc`/`XSetThreadProcessor` and the addresses
  (`RawFileAddress=0x43AB9AC8`).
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

## Installation

1. Dashboard **17559** with the Avatar update data is required.
2. Disconnect Ethernet and Wi-Fi, and turn **auto sign-in off** (the profile
   selection screen must appear).
3. Insert the Memory Unit into the **left/first slot (Mu0)**.
4. Extract `ABadMemUnit-v1.3-Mu0.zip` and copy the contents of the root folder
   `ABadMemUnit-v1.3-Mu0/` (`BadUpdatePayload/`, `Content/`, `launch.ini`, etc.)
   to the root of the Memory Unit.
5. The avatar item/Stage1 is already valid in the included signed profile.
   `BadUpdatePayload/default.xex` is XeUnshackle-Max v1.0.0 and may be replaced
   with your own retail `default.xex`.
6. Do not sign in to the exploit profile. Do not move or delete the profile or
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

`Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` — signed beta
profile, 335872 B, SHA-256
`4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`.

## Verification

- `python3 validate_final.py`: `65 PASS, 3 WARN, 0 ERROR`.
- `unzip -t ABadMemUnit-v1.3-Mu0.zip` passes; the archive has a single root
  directory `ABadMemUnit-v1.3-Mu0/`; `BadUpdatePayload/` contains 9 files with
  the SHA-256 values listed above; the profile SHA-256 matches
  `4cb76f51…c1cfa0`; no old payload directory or old file names remain.
- Hardware flight test of the beta package on Mu0 succeeded (offline, left/first
  slot): ~95% success in ~2 seconds.
- Stage3 uses the prebuilt binary from upstream v1.3; rebuilding Stage3 from
  C++ requires the Xbox 360 XDK, ObjLink and `Stage3/BadUpdateExploit.obj`.

## Safety

- **Dashboard 17559 only.** Do not use with other kernel versions.
- **Non-persistent exploit.** It lives only until the console is powered off or
  rebooted.
- **Offline only.** Disconnect Ethernet and Wi-Fi before use, do not sign in to
  the exploit profile, and never use this on Xbox LIVE.
- **Mu0 only.** Use the left/first Memory Unit slot; do not move or delete the
  profile or `BadUpdatePayload` after launch.
