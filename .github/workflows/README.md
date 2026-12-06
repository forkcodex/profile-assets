# Publishing

The workflow checks for updates daily. Accepted changes are recorded with a source revision and checksum, then deployed together with the existing site. Failed downloads and invalid changes leave the last successful Pages deployment online.

Use **Actions → Publish assets → Run workflow** to check early. To restore a saved version and pause upstream updates, enter the full revision from a file in `docs/versions/`. To follow upstream again, enter `latest`. The current revision and hold status are in `docs/general.json`.
