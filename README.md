This is a hex edited version of aBadAvatar/BadUpdate to work off of Memory Unit's! You must plug it into the first (left) slot as shown in releases. The released build is for the left port (Mu0); Mu1 is not included/shipped (see "Why Mu1 is not included / How to make a Mu1 variant yourself" in the v1.3 section). Please put your dashboards on your HDD's or elsewhere. Aurora took up over 300MB's with its data from cover arts and such. default.xex (XeUnshackled) was included here and that's my fault. Thanks Byrom90! (https://github.com/Byrom90/XeUnshackle) The included payload is now XeUnshackle-Max v1.0.0, a fork by klofi (https://github.com/klofi/XeUnshackle-Max), with credit to Byrom90 for the original XeUnshackle.

# Ramblings

It appears it's a multistep compile. You have to compile ObjLink.exe properly then do the rest. I'm just not sure where to go from there. Stage 3 was never filled out in detail in grimdoomer's base repository for BadUpdate.

# Below is the aBadAvatar README

A real README will come shortly, but until then:
- Ensure your console has the Avatar update data. If you don't have an HDD, you may need to install the official offline System Update 17559 on a formatted USB. **Don't use LIVE to update, just in case Microsoft decides to patch this.**
- A `default.xex` (e.g. XeUnshackle, XeUnshackle-Max (https://github.com/klofi/XeUnshackle-Max) or FreeMyXe) may be included in the release/project; if you want a different payload, put your own `default.xex` in the `BadUpdatePayload` folder (replacing any existing one).
- You can tell if the exploit is running by moving the cursor on the profile select screen. Additionally, the 2 LEDs on the ROL will occasionally swap. Attempting to back out of the selection screen or log in at this point will interfere with the exploit.
- Don't log in to the exploit profile, **especially while on LIVE**. There is a PIN set to prevent accidental logins.
- You should ensure that you are disconnected from both Wi-Fi and Ethernet before using this exploit to prevent LIVE bans. Ethernet is easy, but Wi-Fi requires you to either disconnect before turning off your console, or sacrifice the cold boot aspect (or just don't hook up the 360 to the internet at all).
- Stage 2 is fully buildable start-to-finish without any trickery. **Do not hex-edit Stage1 into the profile.** The profile `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` is a signed CON/STFS package with SHA-1 block hash tables and an RSA-1024 signature; modifying the avatar item without recomputing the STFS hashes and re-signing the package with the console key (`XeKeysConsolePrivateKeySign`) — or with a publicly known community key, e.g. the Horizon key (see step 4 below) — invalidates the package, the console will not expose the avatar item, and the exploit will not launch. Use the signed beta profile bundled in this release. Stage0 is tricky to modify due to compression, but only shows the anti-scam text and performs a stack pivot and can safely be considered static.
- Stage 3 should be built at 0x90110000 instead of 0x98030000. Historically, the old ASM Stage 3 had to be padded up to 0x10000 bytes with `4E 80 00 20` so the module could be properly unloaded; this legacy padding is **not** required for the v1.3 prebuilt Stage 3 (`BadUpdateExploit-Avatar-3rdStage.bin`, 6768 bytes, no padding) — see the v1.3 section below.

# BadUpdate v1.3 (ported to ABadMemUnit)

The project is synchronized with `bibarub/Xbox360BadUpdate` branch `avatar-v1.3-mine` (the working `ABadAvatar v1.3-beta`). What changed:

- **Stage1 is now a multi-device loader.** `Stage1/Avatar/BadUpdateExploit.asm` creates the `PAYLOAD:` symlinks (`\??\PAYLOAD:` / `\System??\PAYLOAD:`) and tries the payload on `\Device\Mass0\BadUpdatePayload`, then `\Device\Mu0\BadUpdatePayload`, then `\Device\Harddisk0\Partition1\BadUpdatePayload`. It uses ROP/`XeKeysReadFile` to read `BadUpdateExploit-Avatar-Data.bin` into `RuntimeDataSegmentAddress` (`0x43570000`) and `BadUpdateExploit-Avatar-2ndStage.bin` into `second_stage_chain_addressA` (`0x43270000`), then performs a stack pivot. Stage1 no longer contains a built-in data segment; `Stage1/Avatar/Avatar.asm` now only holds `XPhysicalAlloc`/`XSetThreadProcessor` and the addresses (`RuntimeDataSegmentAddress`, `second_stage_chain_addressA`, `RawFileAddress=0x43AB9AC8`).
- **The data segment is built separately:** `Common/BadUpdateExploit-Data.asm` (wrapper over `BadUpdateExploit_Data_h.asm` + `BadUpdateExploit_Data.asm`) produces `BadUpdateExploit-Avatar-Data.bin` (884 bytes), which Stage1 loads. For AVATAR, Stage2/Data reference `BadUpdateExploit-Avatar-3rdStage.bin` in `BadUpdatePayload`.
- **Stage3 was rewritten in C++** and is linked via `Stage3/ObjLink` (C#/.NET linker, big-endian COFF). The assembly `Stage3/BadUpdateExploit-3rdStage.asm` and `Stage3/BadUpdatePoc.cpp` were removed; they were replaced by `Stage3/BadUpdateExploit/BadUpdateExploit.cpp`, `ExploitData.h` and `Utilities/`. The prebuilt payload Stage3 (`BadUpdateExploit-Avatar-3rdStage.bin`, 6768 bytes) is the v1.3 architecture; the old ASM Stage3 was padded to `0x10000` bytes with `4E 80 00 20`.
- **Cipher-text lookup table and boot-animation recovery.** Stage2 gains `BadUpdateExploit-2ndStage-BuildCipherTextTable.asm`, `...-FindCipherTextCollision.asm` and `...-RepairBootAnimation.asm`; `Common/` gains `BadUpdateExploit-BootAnimHelperGadgets.asm`, `BadUpdateExploit-MemcpyCipherText.asm` (replacing `MemcpyCipherText.asm`), `KernelExports_Retail_17559.asm` and `Xam_Retail_17559.asm`. Do not disable boot-animation recovery, otherwise the console will be left without `bootanim.xex`.

Build: `build_exploit.bat AVATAR|RBB [RETAIL_BUILD|DEBUG_BUILD]`. The `AVATAR` target uses `GAME_INC_DIR=Stage1\Avatar` and `STAGE3_BASE_ADDR=90110000`; `GAME_SAVE_EXPLOIT=1` is passed to Stage0/Stage1 (AVATAR only), `BadUpdateExploit-Data.asm`, Stage2 and `Stage3/symbol_table.asm`; Stage4 does not receive it. There is no Mu1 build switch. Stage3 is linked via `cl.exe` + `Tools\ObjLink\ObjLink.exe` when `XEDK` is defined and both `ObjLink.exe` and `Stage3\BadUpdateExploit.obj` exist; otherwise the ObjLink step is skipped and the prebuilt `Stage3\BadUpdateExploit-3rdStage.bin` is used. For AVATAR the output files are named `BadUpdateExploit-Avatar-Data.bin`, `BadUpdateExploit-Avatar-2ndStage.bin` and `BadUpdateExploit-Avatar-3rdStage.bin` in `bin\<CONFIG>\Avatar`; the prebuilt payload must be updated too.

## What's new for ABadMemUnit v1.3

- **Signed beta profile (bug fix).** The profile in `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` must be the signed profile from `ABadAvatar_v1.3-beta.zip` (`sha256 4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`, 335872 bytes). The first v1.3 release hex-edited Stage1 into an old profile without recalculating the STFS block hashes (block `0x2c000` and the hash tables around `0xa300`/`0x28048`) and without re-signing, so the console did not expose the avatar item and the exploit did not launch. Use the bundled signed profile as-is.
- **Mu0 only (left/first slot).** The released asset `ABadMemUnit-v1.3-Mu0.zip` is the Mu0 build: only the left Memory Unit port (Mu0) is shipped, and there is no Mu1 asset. Mu1 is not included because no signed v1.3 Mu1 profile is published (see "Why Mu1 is not included / How to make a Mu1 variant yourself" below). Payload paths are `\Device\Mu0\BadUpdatePayload\...`.
- **Payload directory and file names.** The folder is `BadUpdatePayload` (without the extra "d") and contains 9 files: `BadUpdateExploit-Avatar-Data.bin` (884 B, `7b9834fa31fb880b88bff0479852a7beb6cb998326cb6c49c46f594340ae2bcd`), `BadUpdateExploit-Avatar-2ndStage.bin` (362576 B, `56e3b4d74eddbb848c5cb308b34ae08511f799c62bbec3decfa399c4c2a0798a`), `BadUpdateExploit-Avatar-3rdStage.bin` (6768 B, `b75bed8e51448c651a18f2ea9935e91374fba8a51debcc17afb439d49f2ef6fd`), `BadUpdateExploit-4thStage.bin` (65920 B, `25a75b533b110973ea1b94967bf0dff1bbb82e621fa145f12b7862f1e13d3cc9`), `GamerProfile.xex` (110592 B, `a99fb2ae20c4b3ffab9fa5f6a73e5766b49fbed5716e8b4d3752d1b97b83aad4`), `update_data.bin` (45360 B, `141604af68d4ccd24663ce7cad56ad1e2a9ed9467dbb629159ad4d2d6c837cb7`), `xke_update.bin` (20480 B, `88f456c0b0091d691b3723dea190b428b3002443c13b7171b0ae9dafc92b5402`), `default.xex` (3917824 B, XeUnshackle-Max v1.0.0, `73a564354dfeced5b59aae61c0ed97ecc774d62f30af916f1f711d94e2dc9650`) and `BadStorage.xex.dll` (28672 B, `a94eb5a71af2c4fb8960b6d7dcb6aa34845d41b9b928ec7431969d75e2dbfde2`).
- **Requirements.** Dashboard 17559 with Avatar update data; **auto sign-in off** (the profile selection screen is required); Memory Unit in the left/first slot (Mu0); offline (disconnect Ethernet and Wi-Fi); do not sign in to the exploit profile. Do not move or delete the profile or `BadUpdatePayload` after launch.
- **Installation on the Memory Unit.** Extract `ABadMemUnit-v1.3-Mu0.zip` and copy the contents of the root folder `ABadMemUnit-v1.3-Mu0/` (so `BadUpdatePayload/`, `Content/`, `launch.ini`, etc. are at the root of the Memory Unit). The ready-made release directory is `/mnt/storage/Xbox 360/Modding/AbadAvatar's/ABadMemUnit-v1.3-Mu0`.
- **Dashlaunch config.** The `launch.ini` bundled in `ABadMemUnit-v1.3-Mu0` is customized for Memory Unit paths (`Mu:\Xbdm.xex`, `Mu:\JRPC2.xex`, `Mu:\Content\...`, etc.) and sets `liveblock = false`, whereas the default `launch.ini` from XeUnshackle-Max v1.0.0 sets `liveblock = true`. Change the value according to your setup if needed.

The v1.3-beta package has been flight-tested **manually on the console, offline** and works on Mu0 (left/first slot), with roughly 95% success in about 2 seconds. The exploit is non-persistent, and the dashboard must be 17559. Never connect the console to Xbox LIVE.

### Why Mu1 is not included / How to make a Mu1 variant yourself

Mu0 and Mu1 are the same project/container and differ only in the device path inside the Stage1 avatar item: `\Device\Mu0\BadUpdatePayload` (Mu0) versus `\Device\Mu1\BadUpdatePayload` (Mu1). Mu0 and Mu1 are alternative packages; they are not used together and do not fall back to each other.

Why no Mu1 asset is shipped:

- The original `GamzMaka12/ABadMemUnit` repository does not contain a signed Mu1 profile for v1.3 (it publishes no profiles or signing scripts; the old `aBadMu1.zip` release contains an ABadAvatar 1.0 profile, which is incompatible with v1.3-beta).
- The signed profile from `bibarub/ABadAvatar_v1.3-beta` has only the `Mu0` path in Stage1 (Stage1 searches Mass0 → Mu0 → Harddisk0).
- The profile is a CON/STFS package with SHA-1 block hash tables and an RSA-1024 signature, so changing even one byte of the path without recalculating the hashes and re-signing invalidates the package.

How to make a Mu1 profile yourself:

1. Take the shipped signed v1.3 profile `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` (`sha256 4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`).
2. Replace `\Device\Mu0\BadUpdatePayload` with `\Device\Mu1\BadUpdatePayload`: change the single byte `0x30` → `0x31` (`Mu0` → `Mu1`) at offset `0x2e2fe`; the length does not change. Block `0x2e000` is modified.
3. Recalculate the STFS SHA-1 hash of block `0x2e000`, write it into its hash-table entry, then update the affected hash tables/top hash and the header hash (`SHA-1` of `0x344..0xA000`).
4. Re-sign the CON header (`0x22C..0x344`) with PKCS#1 v1.5 SHA-1 using either the key of **your own** console (`XeKeysConsolePrivateKeySign` on a modified console / a console tool, or a PC tool with your own console's keyvault) or a **publicly known community key**. The Horizon public key (`con_*` settings, consoleID `0912ba26e3`, console certificate `X803395-001`, SHA-1 `6228d9d69644490f84a4cb3bf7debf8a3d7343ec`, RSA-1024/PKCS#1 v1.5 SHA-1) is explicitly allowed: it is published in open-source projects (`mrtitanic777/LCEStudio`, `Avexiis/OpenRTM`, `landaire/acceleration`), and the console validates the certificate chain to Microsoft rather than a specific console. Never use personal keys/keyvaults of other people without their explicit permission.
5. Verify the recalculated hashes and the signature.
6. Put the resulting profile at `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` on the Mu1 memory unit with the same 9 files in `BadUpdatePayload` (the package and payload are identical; only the port path differs).

# Below is the original Bad Update README

![banner](https://github.com/user-attachments/assets/e9684c9d-d4db-48a8-9661-53629c20e22e)

Bad Update is a non-persistent software only hypervisor exploit for Xbox 360 that works on the latest (17559) software version. This repository contains the exploit files that can be used on an Xbox 360 console to run unsigned code. This exploit can be triggered using one of the following games:
- Tony Hawk's American Wasteland (NTSC/PAL/RF see [here](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/Tony-Hawk's-American-Wasteland#compatible-versions) for how to identify your version/region)
- Rock Band Blitz (trial or full game, see [here](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/Rock-Band-Blitz) for more information)

**This exploit is NOT persistent!** This means your console will only be in a hacked state (able to run homebrew/unsigned code) for as long as it's kept on. **Once you reboot or power off your console you'll need to run the exploit again**. The exploit cannot be made persistent.

**Your Xbox 360 console must be on dashboard version 17559 in order to use this exploit**. While the exploit can be ported to any system software version I have only built the exploit for the 17559 dashboard version.

For information on how to use the exploit see the Quick Start section below. For information on how the exploit works or how to compile it from scratch see the following wiki pages:
- [Compiling](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/Compiling)
- [Exploit Details](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/Exploit-Details)

# Quick Start
To run the Bad Update exploit you'll need one of the supported games listed above and a USB stick. The following steps give a brief overview of how to run the exploit, for more detailed steps please see the [How To Use](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/How-To-Use) wiki page.
1. Download the Xbox360BadUpdate-Retail-USB.zip file from the releases section and extract the files.
2. Format a USB stick to FAT32.
3. Copy the contents of the folder matching the game you want to use for the exploit to the root of the USB stick.
    * If you're using Tony Hawk's American Wasteland copy the contents of the Tony Hawk's American Wasteland folder to the root of the USB stick.
    * If you're using Rock Band Blitz copy the contents of the Rock Band Blitz folder to the root of the USB stick.
    * The root of the USB stick should contain the following files/folders: BadUpdatePayload, Content, name.txt.
4. Place the unsigned executable you want to run when the exploit triggers into the BadUpdatePayload folder on the USB stick and name it "default.xex" (replace any existing file in the folder). This xex file must be in retail format and have all restrictions removed (see the wiki for how to do this).
5. Insert the USB stick into your Xbox 360 console and power it on.
6. Sign into the Player 1 profile and run the game you're using to trigger the exploit.
    * If you're using Rock Band Blitz, there is no profile included. You can use any local/offline profile, or run the game completely signed out.
7. Follow the instructions for the game you chose to load the hacked game save file and begin the exploit process.
8. The console's ring of light will flash different colors/segments during the exploit process to indicate progress. For information on what the different values mean see the [LED Patterns and Meanings](https://github.com/grimdoomer/Xbox360BadUpdate/wiki/How-To-Use#led-patterns-and-meanings) section of the wiki.
9. Once the exploit triggers successfully the RoL should be fully lit in green. The hypervisor has now been patched to run unsigned executables and your unsigned default.xex file will be run.

The exploit has a 30% success rate and can take up to 20 minutes to trigger successfully. If after 20 minutes the exploit hasn't triggered you'll need to power off your Xbox 360 console and repeat the process from step 5.

# Contributing
Due to continuous spam and lack of moderation controls on GitHub's side I've decided to make this repository read-only. If anyone has any meaningful contributions to make you can contact me directly. Do **NOT** contact me for general support questions or low effort contributions (spelling mistakes, verbiage, etc.), I will not respond and you will be blocked.

# FAQ
**Q: Why do I have to re-run the exploit every time I turn my console on?**  
A: The exploit is not-persistent, it only works for as long as the console is kept on. Once the console is turned off or rebooted you'll need to run the exploit again.

**Q: What does this provide over the RGH Hack/should I use this instead of RGH?**  
A: This is a software only exploit that doesn't require you open your console or perform any soldering to use. Other than that it's inferior to the RGH exploit in every way and should be considered a "proof of concept" and not something you use in place of RGH.

**Q: Can this be turned into a softmod?**  
A: No, the Xbox 360 boot chain is very secure with no attack surface to try and exploit. There will never exist a software only boot-to-hacked-state exploit akin to a "softmod".

**Q: Does this work on winchester consoles?**  
A: Yes it has been confirmed to work on winchester consoles.

**Q: Does this work with the Original Xbox version of Tony Hawk's American Wasteland?**  
A: No, it only works with the Xbox 360 version.

**Q: Can \<insert other skateboarding game here> be used with this?**  
A: No, the Tony Hawk save game exploit is specific to Tony Hawk's American Wasteland and has nothing to do with it being a skateboarding game.

**Q: Can \<insert other music game here> be used with this?**  
A: No, the Rock Band save game exploit is specific to Rock Band Blitz and has nothing to do with it being a music game.

**Q: I ran the exploit and nothing happened?**  
A: The exploit has a 30% success rate. If after running for 20 minutes the exploit hasn't triggered you'll need to reboot your console and try again.

**Q: Why does the exploit only run a single unsigned xex?**  
A: My goal was to hack the hypervisor, not to develop a robust all-in-one homebrew solution. Someone else will need to develop a post-exploit executable that patches in all the quality of life things you would get from something like the RGH exploit.

**Q: Why does the exploit take so long to trigger/have a low success rate?**  
A: The exploit is a race condition that requires precise timing and several other conditions to be met for it to trigger successfully. As such it can take a while for that to happen.
