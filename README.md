# rigel-apps

Applications for [Rigel](https://github.com/emmgr23/NanoKVM-Go), the open source
firmware fork of the Sipeed NanoKVM Go and Go+.

Rigel lists this repository in **Settings > Apps** on every KVM, above the Sipeed
catalogue. An app pushed here shows up there: no server to set up, no file to copy.

## Apps

| Folder | Name | What it does | Runs as | Needs |
| --- | --- | --- | --- | --- |
| boutons | Shortcuts | Six macOS shortcuts on the touchscreen: Spotlight, app switcher, Mission Control, screenshot and more | screen | keyboard |
| comparaison | Screen Compare | Saves reference shots of the Mac screen and shows which areas changed since | screen, AI tools | Mac screen |
| depannage | Troubleshoot | Health summary, heaviest processes and recent errors of a slow or broken Mac | screen, AI tools | Mac link |
| diagnostic | Diagnostic | Checks network, internet, video input, USB link, the computer on the cable and storage | screen, AI tools | |
| etat-boitier | Device Status | Temperature, processor, memory, storage, address and uptime of the KVM | screen, AI tools, web | |
| fiche-materiel | Mac Hardware | Model, chip, memory, storage and macOS version of the Mac on the cable | screen, AI tools | Mac link |
| fichiers | Mac Files | Browse folders, read text files and search by name on the Mac | screen, AI tools, web | Mac link |
| gardien | Mac Watch | Checks the Mac every minute: unreachable, restarted, low battery | background, screen | Mac link |
| latence | Latency Test | Time to capture a frame of the Mac screen, and the round trip of a command | screen | Mac screen, Mac link |
| mini-moniteur | Mini Monitor | The Mac screen on the KVM screen, about two images per second | screen | Mac screen |
| presse-papiers | Clipboard | Reads and writes the clipboard of the Mac | screen, AI tools | Mac link |
| qr-code | QR Code | A QR code on the KVM screen to scan with a phone: text from the AI or the Mac clipboard | screen, AI tools | Mac link |
| recettes | Recipes | Named sequences of Mac commands: updates check, backup status, network | screen, AI tools | Mac link |
| sauvegarde-reglages | Settings Backup | Saves the Rigel settings of the KVM to a file and restores them | screen, AI tools, web | |
| taches | Scheduled Tasks | Mac commands at set times; optional Sunday maintenance | background, screen | Mac link |
| trousseau | Keychain | The AI reads one keychain password, only after you approve on the KVM screen | screen, AI tools | Mac link |

"Mac link" is set once on the KVM web page: **Settings > Mac link**.

## Layout

- One folder per app at the root, ready to install: `app.json` and `main.py`, the
  format of the Sipeed catalogue. The `rigel` section of `app.json` says how the app
  runs and what it needs; the Sipeed firmware ignores it.
- `src/`: the sources. `src/_commun` holds the files shared by every app; the
  packager copies them into each app folder.

## Build and test

    cd src
    python3 outils/empaqueter.py            # writes the app folders at the root, and src/dist/*.zip
    python3 -m unittest discover -s tests   # app logic, with a fake bridge
    python3 tests/rendre_un.py ../boutons out.png   # render one app screen

Then commit the root folders together with `src/`.

## License

GPL-3.0, like the Rigel firmware (see LICENSE).
