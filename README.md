# Ashen PC Co-op Certificate Fix

Fixes broken online co-op on the PC (Steam) version of **Ashen** (2019).

## Why co-op stopped working on PC

Ashen's official matchmaking servers (`filtered-users.ashenmatchmaking.co.nz:23456` and `normal-users.ashenmatchmaking.co.nz:23456`) are still online, but they now use a TLS certificate chained to **GoDaddy TLS Root CA - R1** (issued in August 2025).

The game ships with a bundled root certificate list from 2019 (`Ashen/Content/Certificates/cacert.pem`) inside `pakchunk0-WindowsNoEditor.pak`. Because the new root CA is missing from that 2019 file, Ashen's WebSocket client rejects the server every 6 seconds with:

```text
LogWebSockets: Warning: Lws(Error): server's cert didn't look good, X509_V_ERR = 20: error:00000014:lib(0):func(0):SSL lib
```

As a result, players can never connect to the matchmaking server on PC, even when all in-game multiplayer settings are configured correctly.

## What this fix does

`AshenCertFix_P.pak` is a small Unreal Engine 4.19 patch `.pak` containing **only one text file**: an updated `Ashen/Content/Certificates/cacert.pem` built from:

1. The official Mozilla CA certificate bundle (`https://curl.se/ca/cacert.pem`)
2. GoDaddy's official `GoDaddy TLS Root CA - R1` (`https://certs.godaddy.com/repository/gd_tls_root-r1.crt`, SHA-256 `25cf3da8e9b97addbf92543c2b82527c8a4e2cff2062a6483040d4b64ace719f`)

No executable files are modified, no game files are overwritten, and uninstalling is just deleting the single `.pak` file.

## Installation

**Both players** need to install the file:

1. Download `AshenCertFix_P.pak` from the [Releases](../../releases) page (or build it yourself below).
2. Copy `AshenCertFix_P.pak` into your Ashen `Paks` folder:
   ```text
   ...\SteamLibrary\steamapps\common\Ashen\Ashen\Content\Paks\AshenCertFix_P.pak
   ```
3. Launch the game normally through Steam.

### In-game co-op checklist

Ashen's normal co-op rules still apply once the server connection works:

- Finish the tutorial and leave **Vagrant's Rest** (co-op does not connect inside the town).
- Open **System -> Multiplayer**: enable multiplayer, turn **Disable AI Companion** ON, enable **Use Multiplayer Filter**, and set the exact same code on both PCs.
- Be at roughly the same main boss progression and stand near each other outside town (pressing the companion call button helps).

## Build it yourself (no binary trust needed)

If you prefer generating `AshenCertFix_P.pak` directly from official sources, run the included Python 3 script (standard library only):

```bash
python build_pak.py
```

It downloads both public certificate sources, checks the GoDaddy R1 SHA-256 fingerprint, verifies a live TLS handshake against both Ashen matchmaking servers, and outputs `AshenCertFix_P.pak`.

## Uninstall

Delete `AshenCertFix_P.pak` from `Ashen\Content\Paks\`.
