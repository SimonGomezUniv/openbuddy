# Third-party notices

## OpenCode client in the event plugin

The standalone `integration/openbuddy/dist/index.js` bundle includes the official
`@opencode/client` 2.2.5 and its local service helpers. Source:
<https://github.com/anomalyco/opencode/tree/v2.2.5/packages/client>.
The MIT notice is included in `integration/openbuddy/assets/LICENSES.txt`, copied
to the generated plugin package, and must
accompany copies of the plugin. Node built-in modules remain external.

## SPI SD card driver

`c6lcd/sdcard_spi.py` is adapted from MicroPython's SPI SD card driver:

- Repository: <https://github.com/micropython/micropython-lib>
- Path: `micropython/drivers/storage/sdcard/sdcard.py`, version 0.2.1
- Upstream Git blob: `8f43725860572510b27be2a66aa30da526188410`
- License reference: <https://github.com/micropython/micropython-lib/blob/master/LICENSE>
- Adaptations: a read-only block API, bounded waits, bus-speed switching for
  LCD/SD sharing, explicit byte masks, and a masked SDHC CSD capacity field.

## JC3248W535 AXS15231B LVGL display driver

`s3lcd/vendor/axs15231b.py` and `_axs15231b_init.py` are from
<https://github.com/de-dh/ESP32-JC3248W535-Micropython-LVGL>, Git blobs
`0fc5c3b0d485bd0d431fabf6c24da1b773193486` and
`9427f2fdfb38890f801a832e94b8f03a006c350e`. They retain their upstream
attribution and MIT license, reproduced in `s3lcd/vendor/LICENSE`.
The files are based on work by straga and Kevin G. Schlosser, as noted in them.
The companion capacitive-touch driver `s3lcd/vendor/axs15231.py` is from the
same repository, Git blob `23035cfc9a82af2b0be7bccfbb6b8be04d5b576b`, under the
same MIT license.

### MIT License

Copyright (c) 2013, 2014 micropython-lib contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## Codex Pets assets

Pet images are community assets, not covered by the driver's MIT license.
The selected Super Saiyan Goku Combat pet is shared by **datpham** at
<https://codex-pets.net/#/pets/super-saiyan-goku-combat>.

No redistribution license for the character artwork has been verified. Original
downloads and converted pet packs remain in ignored local directories and are not
shipped in the source distribution or runtime kits. The README GIF and still image
depict this installed pet in an illustrative firmware demonstration, credited to
datpham / Codex Pets; they are not a reusable sprite pack or a grant of rights.
Do not assume that the site's code license grants rights to its community images
or to the original character. The artwork and original character remain subject
to their respective rights holders. Each generated pet manifest records the
source URL and attribution.

## MicroPython display font used by the README generator

`tools/assets/font_petme128_8x8.h` is copied without modification from MicroPython,
Git blob `0ee897d96890869e76256a6c6a104b606fe03f87`:
<https://github.com/micropython/micropython/blob/master/extmod/font_petme128_8x8.h>.
Copyright (c) 2013, 2014 Damien P. George, MIT License. The complete copyright and
license notice is retained in that file. This lets the desktop demonstration use
the same 8x8 glyphs as the firmware instead of substituting a desktop font.
