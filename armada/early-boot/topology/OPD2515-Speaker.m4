# SPDX-License-Identifier: BSD-3-Clause
include(`audioreach/audioreach.m4')
include(`audioreach/stream-subgraph.m4')
include(`audioreach/device-subgraph.m4')
include(`util/route.m4')
include(`util/mixer.m4')
include(`audioreach/tokens.m4')
dnl
ifdef(`OPD2515_TEST_GAIN_LIMIT',
    `define(`VOL_CTRL_MAX', `OPD2515_TEST_GAIN_LIMIT')dnl
     define(`OPD2515_STREAM_GRAPH', `audioreach/subgraph-stream-vol-playback-capped.m4')',
    `define(`OPD2515_STREAM_GRAPH', `audioreach/subgraph-stream-vol-playback.m4')')dnl
STREAM_SG_PCM_ADD(OPD2515_STREAM_GRAPH, FRONTEND_DAI_MULTIMEDIA1,
	`S16_LE', 48000, 48000, 2, 2,
	0x00004001, 0x00004001, 0x00006001, `110000')
dnl Stock ODM backend_conf.xml selects a 32-bit stereo backend at 48 kHz.
dnl SD0 is the initial playback candidate; the physical lane still needs verification.
ifdef(`OPD2515_SPEAKER_SD_LINE',,`define(`OPD2515_SPEAKER_SD_LINE', SD_LINE_IDX_I2S_SD0)')dnl
DEVICE_SG_ADD(audioreach/subgraph-device-i2s-mfc-playback.m4, `Secondary', SECONDARY_MI2S_RX,
	`S32_LE', 48000, 48000, 2, 2,
	LPAIF_INTF_TYPE_LPAIF, I2S_INTF_TYPE_SECONDARY, OPD2515_SPEAKER_SD_LINE, DATA_FORMAT_FIXED_POINT,
	0x00004006, 0x00004006, 0x00006060, `SECONDARY_MI2S_RX')
dnl
STREAM_DEVICE_PLAYBACK_MIXER(SECONDARY_MI2S_RX, ``SECONDARY_MI2S_RX'', ``MultiMedia1'')
STREAM_DEVICE_PLAYBACK_ROUTE(SECONDARY_MI2S_RX, ``SECONDARY_MI2S_RX Audio Mixer'', ``MultiMedia1, stream0.logger1'')
