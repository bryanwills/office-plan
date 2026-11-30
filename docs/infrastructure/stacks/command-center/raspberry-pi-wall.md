# Raspberry Pi wall display

Glanceable `/wall` view on a TV or old monitor. The API is only reachable on
Tailscale (same as the browser URL).

## Recommended: Pi + Chromium kiosk

1. Install **Raspberry Pi OS Lite** or Desktop on the Pi.
2. Join Tailscale: `curl -fsSL https://tailscale.com/install.sh | sh` then `sudo tailscale up`.
3. Install Chromium if you used Lite: `sudo apt install -y chromium-browser unclutter`.
4. Disable screen blanking in `/etc/xdg/lxsession/LXDE-pi/autostart` or your desktop autostart:

   ```
   @xset s off
   @xset -dpms
   @xset s noblank
   ```

5. Kiosk autostart (example `~/.config/autostart/kiosk.desktop`):

   ```ini
   [Desktop Entry]
   Type=Application
   Name=CommandCenterWall
   Exec=chromium-browser --kiosk --noerrdialogs --disable-session-crashed-bubble \
     https://netcup-gateway.taild5c0d3.ts.net/wall
   ```

6. Optional nightly reboot for stability (`sudo crontab -e`):

   ```cron
   0 4 * * * /sbin/reboot
   ```

Touch care buttons on `/wall` work without a keyboard.

## ESP32 note (honest)

`GET /api/wall` is HTTPS on a Tailscale hostname. ESP32 does not run Tailscale
natively, so it cannot call that URL directly.

Options:

- **Pi relay (simple):** a small Python or Node script on the Pi polls
  `https://netcup-gateway.taild5c0d3.ts.net/api/wall` and serves a stripped JSON
  endpoint on `http://127.0.0.1:8765/wall` for a local ESP32 over Wi-Fi.
- **LAN-only fallback:** only if you deliberately expose a read-only wall JSON
  endpoint on the Pi LAN (not on the public internet). Prefer the relay pattern.

For most setups, a Pi in kiosk mode is less work and matches the touch UI already
in `wall.html`.