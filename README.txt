OSD 255 v5: independent page rectangles — BLITZ F435 analog

Select any page 1..255 in the custom OSD tab. Enable Camera Frame in its
element list. Set Width, Height, Left and Top, or drag the rectangle in
the preview. Save stores edits for all changed pages. Each page has its
own rectangle size and position. Copy page also copies its rectangle.
Left and Top are zero-based character-cell coordinates.
New/unedited pages inherit the existing shared camera frame. Editing a
page's rectangle leaves other pages unchanged. Other OSD element positions
and formatting remain shared. One rectangle is available per page.

Both the v5 firmware and updated app are required for independent rectangles.
With older v4 firmware the updated app retains shared frame controls.
Extract all files and launch Start-OSD-Editor.cmd (Python 3 + Chrome/Edge).
The local editor listens on http://127.0.0.1:8794/.
Save edits before refreshing an already-open editor. Firmware target is
IFLIGHT_BLITZ_F435 / AT32F435G only. This is a custom Betaflight 2026.6.2 build.
Preserve a fresh backup before installation; validate live video on the bench
with propellers removed before flight.

Potentiometer: AUX5 / radio CH9, direct mapping 1000..2000 to pages 1..255,
100 ms settling. Full-resolution received channel values are required to
reach every page. Other existing page behavior is unchanged from v4.

Validation: target firmware and app build; OSD unit tests; app editor tests;
real SITL MSP writes/reads 255 different rectangles and checks persistence
after restart, invalid-command rejection and unchanged legacy layouts.
CLI diff/save/reload restores rectangles. See validation logs.
Live analog video and physical knob testing require the aircraft and goggles.

Source/rebuild (GPL, licenses included):
Firmware https://github.com/betaflight/betaflight
base e0b7bb01b17b21351057e9ead2d1ab39dd44fa16
config submodule 3a406c5c30c20d7c3bc7dd5ed547cca961baf0a9
git apply firmware.patch; git submodule update --init --recursive
Arm GNU 13.3.Rel1; make -j8 CONFIG=IFLIGHT_BLITZ_F435
Includes upstream AT32 startup fix https://github.com/betaflight/betaflight/pull/15934
App https://github.com/betaflight/betaflight-configurator
base 091127c1a5b15268321b0e5b71b8cec89f1de56b
git apply app.patch; npm ci; npm run build (output src/dist)
Declared Node 24; verified locally with Node 22.17.1.
Private MSPv2 commands 0x3F04/0x3F05 read/write a page rectangle; page
selection/masks remain compatible with the previous 0x3F00..0x3F03 protocol.
Separate PG 2041 stores geometry (1020 bytes). Zero width inherits the global
frame; existing page mask and selector groups retain their versions/layouts.
