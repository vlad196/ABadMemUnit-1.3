# ABadMemUnit v1.3

**BadUpdate v1.3** (from `bibarub/avatar-v1.3`) ported to the Memory Unit-based
ABadAvatar entry point for dashboard **17559**. ABadMemUnit is a fork of
ABadAvatar/BadUpdate that is launched from a Memory Unit instead of a USB drive
or hard disk; the Memory Unit paths are hard-coded per port (Mu0 and Mu1).

## Assets

| Asset | Description | Size | SHA-256 |
| --- | --- | --- | --- |
| `ABadMemUnit-v1.3-Mu0.zip` | Mu0 Memory Unit port (`\Device\Mu0\BadUpdatePayloaded\...`) | 124,939,160 bytes (119.2 MiB) | `68e7a0c8f940898228349bfa063723dcd6b52f346ec6ecfdc0b44fcc5ab366be` |
| `ABadMemUnit-v1.3-Mu1.zip` | Mu1 Memory Unit port (`\Device\Mu1\BadUpdatePayloaded\...`) | 124,963,125 bytes (119.2 MiB) | `4ec9ad08b590f781edf6db6bc26c137b3e78eb1d4b3ebc504f1a4d24b18114d9` |

Each archive has a single root directory (`ABadMemUnit-v1.3-Mu0/` or
`ABadMemUnit-v1.3-Mu1/`) containing `BadUpdatePayloaded/`, `Content/`,
`name.txt`, `ExtendedSystem.Partition` and the bundled applications/homebrew.

## Highlights and what changed

- **Compact Stage1 loader.** `Stage1/Avatar/BadUpdateExploit.asm` uses
  ROP/`XeKeysReadFile` to read `BadUpdateExploit-Data.bin` into
  `RuntimeDataSegmentAddress` (`0x43570000`) and
  `BadUpdateExploit-2ndStage.bin` into `second_stage_chain_addressA`
  (`0x43270000`), then performs a stack pivot. Stage1 no longer has a built-in
  data segment; `Stage1/Avatar/Avatar.asm` only holds
  `XPhysicalAlloc`/`XSetThreadProcessor` and the addresses
  (`RawFileAddress=0x43AB9AC8`). Stage1 is 1344 B and fits the avatar-item
  slot (profile `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B`,
  Stage1 at `0x2c200`, slot to `0x2e77b`, ~9595 B).
- **Separate data segment.** `Common/BadUpdateExploit-Data.asm` wraps
  `BadUpdateExploit_Data_h.asm` + `BadUpdateExploit_Data.asm` and is built into
  `Common/BadUpdateExploit-Data.bin`, which Stage1 loads.
- **Stage2 v1.3.** Adds the cipher-text lookup table
  (`BadUpdateExploit-2ndStage-BuildCipherTextTable.asm`), the collision search
  (`BadUpdateExploit-2ndStage-FindCipherTextCollision.asm`) and boot animation
  recovery (`BadUpdateExploit-2ndStage-RepairBootAnimation.asm`), plus
  `Common/BadUpdateExploit-BootAnimHelperGadgets.asm`,
  `Common/BadUpdateExploit-MemcpyCipherText.asm`,
  `Common/KernelExports_Retail_17559.asm` and `Common/Xam_Retail_17559.asm`.
  Boot-animation recovery must not be disabled (`bootanim.xex`).
- **Stage3 in C++/ObjLink.** The old ASM Stage3 (`Stage3/BadUpdateExploit-3rdStage.asm`)
  and `Stage3/BadUpdatePoc.cpp` were replaced by `Stage3/BadUpdateExploit/`
  (`BadUpdateExploit.cpp`, `ExploitData.h`, `Utilities/`), linked with
  `Stage3/ObjLink`. The prebuilt `BadUpdateExploit-3rdStage.bin` is 6768 B and
  is loaded at `0x90110000`; the legacy `0x10000`-byte `4E 80 00 20` padding is
  not required for this v1.3 binary.
- **Mu0/Mu1 build switch.** `build_exploit.bat AVATAR|RBB [RETAIL_BUILD|DEBUG_BUILD] [MU1]`
  builds `AVATAR` with `GAME_INC_DIR=Stage1\Avatar` and `STAGE3_BASE_ADDR=90110000`.
  Default AVATAR paths use `\Device\Mu0\BadUpdatePayloaded\...`; the third
  argument `MU1` adds `--defsym MU1=1` and switches them to
  `\Device\Mu1\BadUpdatePayloaded\...`. Non-AVATAR targets (RBB/THAW) keep the
  old `Mass0`/`Harddisk0` paths.
- **Build script updates.** `build_exploit.bat` builds Stage0/Stage1 (AVATAR
  only), `BadUpdateExploit-Data.bin`, Stage2, `Stage3/symbol_table.asm` and
  Stage4, and links Stage3 through `Tools\ObjLink\ObjLink.exe` when both it and
  `Stage3\BadUpdateExploit.obj` exist; otherwise the prebuilt Stage3 is used.
- **Static validation and docs.** Added `validate_final.py`; `README.md` is
  fully translated to English and commit messages are in English.

## Installation

1. Download the archive matching your Memory Unit port (`ABadMemUnit-v1.3-Mu0.zip`
   for Mu0 or `ABadMemUnit-v1.3-Mu1.zip` for Mu1).
2. Extract it and copy the contents of its root folder (including `Content/` and
   `BadUpdatePayloaded/`) to the root of the Memory Unit.
3. The avatar item/Stage1 is already patched in the included profile.
   `BadUpdatePayloaded/default.xex` is the payload and may be replaced with your
   own retail `default.xex`.
4. `BadUpdatePayloaded/` contains `BadUpdateExploit-Data.bin`,
   `BadUpdateExploit-2ndStage.bin`, `BadUpdateExploit-3rdStage.bin`,
   `BadUpdateExploit-4thStage.bin`, `GamerProfile.xex`, `update_data.bin`,
   `xke_update.bin` and `default.xex`.

## Safety and testing status

- **Dashboard 17559 only.** Do not use with other kernel versions.
- **Non-persistent exploit.** It lives only until the console is powered off or
  rebooted; the success rate is ~30%.
- **Offline only.** Disconnect Ethernet and Wi-Fi before use, do not sign in to
  the exploit profile, and never use this on Xbox LIVE.
- **Static validation only.** Stage0/Stage1/Data/Stage2/`symbol_table`/Stage4
  were built with XePatcher v3.1 on Windows 7; Stage3 uses the prebuilt binary
  from upstream v1.3. No hardware flight test was performed. Rebuilding Stage3
  from C++ requires the Xbox 360 XDK, ObjLink and `Stage3/BadUpdateExploit.obj`.

## Verification

- `python3 validate_final.py`: `53 PASS, 3 WARN, 0 ERROR` on the tagged tree.
- Archive checksums are listed in the Assets table above; both zips pass
  `unzip -t`, contain a single root directory and match their Mu0/Mu1 paths.
